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
``statechart_node`` stops cleanly at SIGINT and SIGTERM with goals open.

The chart holds a goal of its own action server open (the job) and, in the
state the job leads to, an action goal on a server in this test. Then the
node gets SIGINT or SIGTERM: it must ask the server to cancel, end the job
goal, and exit with code 0 within 5 s, without an error or a crash. Also with
a server that never confirms the cancel. Before 0.1.10 rclpy's signal
handler shut ROS down first: the cancel never reached the server, the job
goal ended with an error ("publisher's context is invalid"), and the node
exited while the goal's cancel thread and the timers destroying its action
clients still ran, which in a larger application crashed about one stop in
three with SIGSEGV.
``STATECHART_SHUTDOWN_REPEATS`` (default 2) repeats each case.
"""

import os
import signal
import subprocess
import sys
import threading
import time

from example_interfaces.action import Fibonacci
import pytest
import rclpy
from rclpy.action import ActionClient, ActionServer, CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor

NS = 'https://github.com/jerry73204/ros2_statechart/ns/1'
CHART = f"""<?xml version="1.0" encoding="UTF-8"?>
<scxml xmlns="http://www.w3.org/2005/07/scxml" xmlns:ros="{NS}"
       version="1.0" datamodel="python" initial="idle">
  <ros:action_server name="/sdt/job" type="example_interfaces/action/Fibonacci"
                     event="job" result_on="done.state.busy"/>
  <state id="idle">
    <transition event="job" target="busy"/>
  </state>
  <state id="busy">
    <ros:action server="/sdt/drive" type="example_interfaces/action/Fibonacci"/>
    <ros:outcome status="succeeded aborted canceled rejected unavailable" target="idle"/>
    <ros:ignore event="job"/>
  </state>
</scxml>
"""
REPEATS = int(os.environ.get('STATECHART_SHUTDOWN_REPEATS', '2'))


@pytest.fixture
def ros():
    rclpy.init()
    node = rclpy.create_node('shutdown_test')
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    threading.Thread(target=executor.spin, daemon=True).start()
    node.closing = threading.Event()
    yield node
    node.closing.set()
    executor.shutdown()
    node.destroy_node()
    rclpy.try_shutdown()


def drive_server(node, confirms):
    """Return an Event set when a goal arrives; goals stay open until cancelled."""
    got_goal = threading.Event()
    node.cancel_asked = threading.Event()

    def cancel(_handle):
        node.cancel_asked.set()
        return CancelResponse.ACCEPT if confirms else CancelResponse.REJECT

    def execute(goal_handle):
        got_goal.set()
        while not goal_handle.is_cancel_requested and not node.closing.is_set():
            time.sleep(0.05)
        if goal_handle.is_cancel_requested:
            goal_handle.canceled()
        else:
            goal_handle.abort()
        return Fibonacci.Result()

    node.server = ActionServer(
        node, Fibonacci, '/sdt/drive', execute, callback_group=ReentrantCallbackGroup(),
        cancel_callback=cancel)
    return got_goal


@pytest.mark.parametrize('repeat', range(REPEATS))
@pytest.mark.parametrize('signum,confirms', [(signal.SIGINT, True), (signal.SIGTERM, True),
                                             (signal.SIGINT, False)],
                         ids=['sigint', 'sigterm', 'sigint-never-confirmed'])
def test_stops_cleanly_with_goals_open(ros, tmp_path, signum, confirms, repeat):
    chart = tmp_path / 'hold.scxml'
    chart.write_text(CHART)
    got_goal = drive_server(ros, confirms)
    proc = subprocess.Popen(
        [sys.executable, '-c', 'from statechart_ros.node import main; main()',
         '--ros-args', '-r', '__node:=sdt_chart', '-p', f'chart:={chart}',
         '-p', 'check_interface:=0.0'],
        env=dict(os.environ, PYTHONFAULTHANDLER='1'),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        client = ActionClient(ros, Fibonacci, '/sdt/job')
        assert client.wait_for_server(timeout_sec=30), 'the chart node did not start'
        accepted = None
        give_up = time.monotonic() + 30
        while time.monotonic() < give_up:   # the chart activates shortly after its server
            future = client.send_goal_async(Fibonacci.Goal(order=1))
            deadline = time.monotonic() + 5
            while not future.done() and time.monotonic() < deadline:
                time.sleep(0.02)
            if future.done() and future.result().accepted:
                accepted = future.result()
                break
            time.sleep(0.1)
        assert accepted, 'the job goal was not accepted'
        assert got_goal.wait(15), 'the chart did not send its goal'
        job = accepted.get_result_async()
        time.sleep(0.1)
        proc.send_signal(signum)
        start = time.monotonic()
        out, _ = proc.communicate(timeout=20)
        took = time.monotonic() - start
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
    assert 'Fatal Python error' not in out, out
    assert proc.returncode == 0, f'exit code {proc.returncode}:\n{out}'
    assert took < 5.0, f'took {took:.1f} s to stop:\n{out}'
    assert 'Traceback' not in out and 'is invalid' not in out, out
    assert ros.cancel_asked.is_set(), f'the goal was not cancelled at the server:\n{out}'
    deadline = time.monotonic() + 2
    while not job.done() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert job.done(), f'the job goal did not end:\n{out}'
