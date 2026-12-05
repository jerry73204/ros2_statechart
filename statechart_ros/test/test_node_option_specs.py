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


"""Option specs: a slot's option described by one YAML file (P10)."""

import os
import threading

from charts_util import doc
import pytest
import rclpy
from rclpy.executors import MultiThreadedExecutor
from statechart_ros.loader import load_chart
from statechart_ros.slots import options_for
from statechart_ros.spin import spin
from statechart_ros.validate import errors, validate
from test_node import wait_for
from test_node_composition import send, start_node, stop_node
import yaml

SLOT = 'test.spec_step'
# HOLD runs until `finish`; `hold` ends it in `held`, whose donedata is the checkpoint
HOLD_CHART = ('<state id="RUNNING">'
              '<transition event="hold" target="held"/>'
              '<transition event="finish" target="succeeded"/></state>'
              '<final id="held"><donedata>'
              '<param name="checkpoint" expr="checkpoint + 1"/>'
              '<param name="label" expr="label"/></donedata></final>'
              '<final id="succeeded"/>')
HOLD_SPEC = {'name': 'HOLD',
             'params': {'checkpoint': {'type': 'int', 'default': 0}, 'label': 'str'},
             'outcomes': ['succeeded', 'held'],
             'interrupt': 'hold', 'claims': ['drive']}
PASS_CHART = '<state id="S"><transition target="succeeded"/></state><final id="succeeded"/>'
PARENT = ('<datamodel><data id="kind" expr="\'\'"/></datamodel>'
          '<state id="top" initial="IDLE">'
          '<ros:ignore event="go_hold go_pass hold finish leave"/>'
          '<state id="IDLE">'
          '<transition event="go_hold" target="PROC"><assign location="kind" expr="\'HOLD\'"/>'
          '</transition>'
          '<transition event="go_pass" target="PROC"><assign location="kind" expr="\'PASS\'"/>'
          '</transition></state>'
          '<state id="PROC">'
          f'<ros:slot name="{SLOT}" select="kind" data="step_data" '
          'outcomes="succeeded held failed" autoforward="true"/>'
          '<ros:outcome status="held" cond="note_result" target="HELD"/>'
          '<ros:outcome status="succeeded" target="OK"/>'
          '<ros:outcome status="*" target="FAILED"/>'
          '<transition event="leave" target="IDLE"/></state>'
          + ''.join(f'<state id="{s}"><transition event="leave" target="IDLE"/></state>'
                    for s in ('OK', 'HELD', 'FAILED'))
          + '</state>')
SERVICE = '<ros:service_server name="~/command" type="statechart_ros_msgs/srv/SendEvent"/>'


class SpecModel:
    """Builders and guards of the parent chart."""

    results = []

    def __init__(self, node=None):
        pass

    def step_data(self, datamodel):
        return {'checkpoint': 4} if datamodel.kind == 'HOLD' else {}

    def note_result(self, result):
        SpecModel.results.append(dict(result))
        return True


def chart_doc(body):
    """Return an option chart document (its first state is the initial one)."""
    return doc(body, initial=body.split('<state id="', 1)[1].split('"', 1)[0], model=False)


def install(root, monkeypatch, package, table, files):
    """Install files and a slot registration into a prefix on AMENT_PREFIX_PATH."""
    share = root / 'share' / package
    for rel, content in files.items():
        (share / rel).parent.mkdir(parents=True, exist_ok=True)
        (share / rel).write_text(content if isinstance(content, str)
                                 else yaml.safe_dump(content))
    index = root / 'share' / 'ament_index' / 'resource_index'
    for kind, text in (('statechart_slots', yaml.safe_dump(table)), ('packages', '')):
        (index / kind).mkdir(parents=True, exist_ok=True)
        (index / kind / package).write_text(text)
    paths = [str(root)] + [p for p in os.environ.get('AMENT_PREFIX_PATH', '').split(os.pathsep)
                           if p and p != str(root)]
    monkeypatch.setenv('AMENT_PREFIX_PATH', os.pathsep.join(paths))
    return share


def hold_files(spec=None, chart=HOLD_CHART):
    return {'actions/HOLD/action.yaml': spec or HOLD_SPEC,
            'actions/HOLD/chart.scxml': chart_doc(chart)}


@pytest.fixture(scope='module')
def ros():
    rclpy.init()
    executor = MultiThreadedExecutor(num_threads=8)
    threading.Thread(target=spin, args=(executor,), daemon=True).start()
    yield executor
    executor.shutdown()
    rclpy.shutdown()


@pytest.fixture
def steps(tmp_path, monkeypatch):
    """One package: HOLD by spec (chart beside), PASS by spec (chart named), OLD by path."""
    files = hold_files()
    files['actions/PASS/action.yaml'] = {'name': 'PASS', 'chart': '../../charts/pass.scxml',
                                         'outcomes': 'succeeded'}
    files['charts/pass.scxml'] = chart_doc(PASS_CHART)
    files['charts/old.scxml'] = chart_doc(PASS_CHART)
    return install(tmp_path / 'prefix', monkeypatch, 'spec_steps',
                   {SLOT: {'specs': 'actions/*/action.yaml', 'OLD': 'charts/old.scxml'}},
                   files)


def parent_chart(tmp_path):
    path = tmp_path / 'parent.scxml'
    path.write_text(doc('<ros:model class="test_node_option_specs:SpecModel"/>' + SERVICE
                        + PARENT, initial='top', model=False))
    return path


def messages(tmp_path):
    return [str(f) for f in errors(validate(load_chart(str(parent_chart(tmp_path)))))]


def test_specs_registered_by_glob_are_options_beside_paths(steps):
    found, problems = options_for(SLOT)
    assert sorted(found) == ['HOLD', 'OLD', 'PASS'] and not problems, problems
    assert found['HOLD'].path == str(steps / 'actions' / 'HOLD' / 'chart.scxml')
    assert found['HOLD'].source == str(steps / 'actions' / 'HOLD' / 'action.yaml')
    assert found['PASS'].path == str(steps / 'charts' / 'pass.scxml')
    assert found['OLD'].path == str(steps / 'charts' / 'old.scxml')
    assert found['OLD'].spec is None and found['OLD'].outcomes is None
    assert found['PASS'].outcomes == ('succeeded',)


def test_unknown_keys_come_back_with_the_option(steps):
    found, _ = options_for(SLOT)
    hold = found['HOLD']
    assert (hold.slot, hold.name, hold.package) == (SLOT, 'HOLD', 'spec_steps')
    assert hold.spec == HOLD_SPEC
    assert hold.spec['claims'] == ['drive'] and hold.spec['interrupt'] == 'hold'
    assert hold.params == {'checkpoint': {'type': 'int', 'default': 0}, 'label': {'type': 'str'}}


def test_params_become_the_options_datamodel_with_their_defaults(steps):
    found, _ = options_for(SLOT)
    child = load_chart(found['HOLD'].path, spec_params=found['HOLD'].defaults)
    assert child.data['checkpoint'] == '0' and child.data['label'] == 'None'
    assert '<data id="checkpoint" expr="0"/>' in child.engine_doc
    assert not errors(validate(child))


def test_a_parent_with_spec_options_validates(steps, tmp_path):
    assert messages(tmp_path) == []


def test_a_chart_repeating_a_parameter_as_data_is_rule_11(tmp_path, monkeypatch):
    repeated = '<datamodel><data id="label" expr="\'x\'"/></datamodel>' + HOLD_CHART
    install(tmp_path / 'prefix', monkeypatch, 'spec_steps', {SLOT: {'specs': 'actions/*/*.yaml'}},
            hold_files(chart=repeated))
    found = messages(tmp_path)
    assert any('[rule 11]' in m and 'actions/HOLD/chart.scxml' in m and 'label' in m
               for m in found), found


def test_outcomes_outside_the_slot_and_finals_outside_the_spec_are_rule_5(
        tmp_path, monkeypatch):
    spec = dict(HOLD_SPEC, outcomes=['held', 'exploded'])
    install(tmp_path / 'prefix', monkeypatch, 'spec_steps', {SLOT: {'specs': 'actions/*/*.yaml'}},
            hold_files(spec=spec))
    found = messages(tmp_path)
    assert any('[rule 5]' in m and 'HOLD/action.yaml (exploded) are not among the slot' in m
               for m in found), found
    assert any('[rule 5]' in m and 'option HOLD ends in succeeded, not among the outcomes of'
               in m for m in found), found


def test_the_same_name_in_two_packages_is_an_error_naming_both_files(tmp_path, monkeypatch):
    install(tmp_path / 'a', monkeypatch, 'steps_a', {SLOT: {'specs': 'actions/*/*.yaml'}},
            hold_files())
    install(tmp_path / 'b', monkeypatch, 'steps_b', {SLOT: {'specs': 'actions/*/*.yaml'}},
            hold_files())
    found, problems = options_for(SLOT)
    assert 'HOLD' not in found
    assert problems == [f'slot "{SLOT}": option "HOLD" is registered more than once: '
                        f'{tmp_path}/a/share/steps_a/actions/HOLD/action.yaml (steps_a), '
                        f'{tmp_path}/b/share/steps_b/actions/HOLD/action.yaml (steps_b)']
    assert any('registered more than once' in m for m in messages(tmp_path))


def test_a_spec_without_name_or_chart_and_an_empty_glob_are_errors(tmp_path, monkeypatch):
    files = {'actions/A/action.yaml': {'params': {'x': 'int'}},
             'actions/B/action.yaml': {'name': 'B'},
             'actions/C/action.yaml': {'name': 'C', 'params': {'not ok': 'int', 'y': 3}},
             'actions/C/chart.scxml': chart_doc(PASS_CHART)}
    share = install(tmp_path / 'prefix', monkeypatch, 'spec_steps',
                    {SLOT: {'specs': ['actions/*/action.yaml', 'none/*.yaml']}}, files)
    found, problems = options_for(SLOT)
    assert found == {}
    actions = share / 'actions'
    assert f'{actions}/A/action.yaml: a spec needs a "name"' in problems
    assert f'{actions}/B/action.yaml: the chart {actions}/B/chart.scxml does not exist' \
        in problems
    assert f'{actions}/C/action.yaml: parameter "not ok" is not a Python identifier' in problems
    assert any(p.startswith(f'{actions}/C/action.yaml: parameter "y" must be a type name')
               for p in problems), problems
    assert any('"none/*.yaml" matches no file' in p for p in problems), problems
    assert len(messages(tmp_path)) >= 4


def test_an_autoforwarded_event_ends_the_option_with_its_donedata(ros, steps, tmp_path):
    SpecModel.results.clear()
    node = start_node(ros, 'option_specs1', parent_chart(tmp_path))
    try:
        send(node, 'go_hold')
        assert wait_for(lambda: 'PROC/HOLD/RUNNING' in node.runner.snapshot()['active'])
        send(node, 'hold')
        assert wait_for(lambda: node.runner.configuration() == ['top', 'HELD'])
        assert SpecModel.results == [{'checkpoint': 5, 'label': None}]
        send(node, 'leave')
        send(node, 'go_pass')
        assert wait_for(lambda: node.runner.configuration() == ['top', 'OK'])
    finally:
        stop_node(ros, node)
