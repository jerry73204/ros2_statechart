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
``StatechartNode.destroy_node`` frees the node in the RMW, not only in Python.

rclpy's ``LifecycleNode`` (Jazzy at least) never destroys its lifecycle
state machine, which holds the node's rcl handle. The node then stayed in
the ROS graph after ``destroy_node``, its DDS participant and receive threads
outlived ``rclpy.shutdown``, and the process exit unloaded the RMW library
under those threads: ``statechart_node`` died with SIGSEGV at shutdown about
once in a hundred stops, more often with traffic (0.1.10 and earlier).
"""

import time

import rclpy
from rclpy.lifecycle import TransitionCallbackReturn
from rclpy.parameter import Parameter
from statechart_ros.loader import ROS_NS
from statechart_ros.node import StatechartNode

CHART = f"""<scxml xmlns="http://www.w3.org/2005/07/scxml" xmlns:ros="{ROS_NS}"
  version="1.0" datamodel="python" initial="a">
  <state id="a"><transition event="go" target="b"/></state>
  <state id="b"><transition event="back" target="a"/></state>
</scxml>"""


def test_destroyed_node_leaves_the_graph(tmp_path):
    path = tmp_path / 'tiny.scxml'
    path.write_text(CHART)
    rclpy.init()
    try:
        observer = rclpy.create_node('destroy_node_observer')
        chart = StatechartNode('destroy_node_chart', parameter_overrides=[
            Parameter('chart', value=str(path))])
        assert chart.trigger_configure() == TransitionCallbackReturn.SUCCESS
        assert chart.trigger_activate() == TransitionCallbackReturn.SUCCESS

        def listed():
            return 'destroy_node_chart' in observer.get_node_names()

        deadline = time.monotonic() + 10
        while not listed() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert listed(), 'the chart node never appeared in the graph'
        chart.trigger_shutdown()
        chart.destroy_node()
        deadline = time.monotonic() + 10
        while listed() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not listed(), 'the chart node is still in the graph after destroy_node'
        observer.destroy_node()
    finally:
        rclpy.try_shutdown()
