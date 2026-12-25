# Copyright 2026 The ros2_statechart Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
The ``viewer`` stops cleanly at SIGINT and SIGTERM with a browser connected.

A client holds the event stream open, then the viewer gets the signal: it
must end the stream, close its port, and exit with code 0 within 5 s,
without a traceback or a thread left running. Before, rclpy's signal handler
shut ROS down first and the HTTP server was stopped only afterwards.
"""

import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request

import pytest


def start_viewer():
    proc = subprocess.Popen(
        [sys.executable, '-c', 'from statechart_ros_viewer.node import main; main()',
         '--ros-args', '-r', '__node:=sdt_viewer', '-p', 'port:=0',
         '-p', 'address:=127.0.0.1'],
        env=dict(os.environ, PYTHONFAULTHANDLER='1', PYTHONUNBUFFERED='1'),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lines = []
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        line = proc.stdout.readline()
        if not line:
            break
        lines.append(line)
        found = re.search(r'statechart viewer on http://127\.0\.0\.1:(\d+)/', line)
        if found:
            return proc, int(found.group(1)), lines
    proc.kill()
    raise AssertionError('the viewer did not start:\n' + ''.join(lines))


@pytest.mark.parametrize('signum', [signal.SIGINT, signal.SIGTERM], ids=['sigint', 'sigterm'])
def test_stops_cleanly_with_a_stream_open(signum):
    proc, port, lines = start_viewer()
    try:
        stream = urllib.request.urlopen(f'http://127.0.0.1:{port}/api/events', timeout=10)
        assert stream.readline().startswith(b'event: charts'), 'no event stream'
        ended = threading.Event()

        def read_to_end():
            try:
                while stream.read(1):
                    pass
            except OSError:
                pass
            ended.set()

        threading.Thread(target=read_to_end, daemon=True).start()
        proc.send_signal(signum)
        start = time.monotonic()
        out, _ = proc.communicate(timeout=20)
        took = time.monotonic() - start
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
    out = ''.join(lines) + out
    assert 'Fatal Python error' not in out, out
    assert proc.returncode == 0, f'exit code {proc.returncode}:\n{out}'
    assert took < 5.0, f'took {took:.1f} s to stop:\n{out}'
    assert 'Traceback' not in out and 'still running' not in out, out
    assert ended.wait(2), 'the event stream did not end'
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection(('127.0.0.1', port), timeout=2)
