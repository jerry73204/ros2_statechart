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
The options of slots, registered by installed packages (FORMAT.md section 5).

A package registers child charts for a slot by installing
``share/ament_index/resource_index/statechart_slots/<package>``, a YAML
mapping from slot to option to chart; a chart is a path relative to the
package's share directory or a ``package://`` URL. A slot may instead name
spec files by a glob (or a list of globs) under ``specs``; each spec is a
YAML mapping with ``name``, optional ``chart``, ``params`` and ``outcomes``,
and the application's own keys::

    step:
      PASS_DOOR: charts/pass_door.scxml
      specs: actions/*/action.yaml
"""
import glob
import os

import yaml

RESOURCE_TYPE = 'statechart_slots'
SPECS = 'specs'
SPEC_CHART = 'chart.scxml'


class Option:
    """
    One registered option: its slot, name, chart file, package and spec.

    ``spec`` is the whole mapping of the option's spec file, keys of the
    application included, or ``None`` for an option registered by path;
    ``source`` is the file that registered it (the spec, or the resource
    index entry).
    """

    def __init__(self, slot, name, path, package, spec=None, source=None):
        self.slot = slot
        self.name = name
        self.path = path
        self.package = package
        self.spec = spec
        self.source = source

    @property
    def params(self):
        """Return the spec's parameters as name -> {'type': ..., 'default': ...}."""
        params = (self.spec or {}).get('params') or {}
        if not isinstance(params, dict):
            return {}
        result = {}
        for name, value in params.items():
            entry = dict(value) if isinstance(value, dict) else {'type': value}
            result[str(name)] = entry
        return result

    @property
    def defaults(self):
        """Return the initial datamodel values the spec declares: name -> default or None."""
        return {name: entry.get('default') for name, entry in self.params.items()}

    @property
    def outcomes(self):
        """Return the spec's outcomes as a tuple, or None when it does not list them."""
        outcomes = (self.spec or {}).get('outcomes')
        if outcomes is None:
            return None
        if isinstance(outcomes, str):
            return tuple(outcomes.split())
        return tuple(str(o) for o in outcomes)

    def __repr__(self):
        return (f'Option({self.slot!r}, {self.name!r}, {self.path!r}, {self.package!r}, '
                f'{self.spec!r})')


def registered():
    """
    Return every registration as ``(options, problems)``.

    ``options`` maps slot to option name to a list of Options (more than one
    when registrations disagree); ``problems`` lists registrations that
    cannot be read.
    """
    options, problems = _scan()
    return options, [message for _slot, message in problems]


def options_for(slot):
    """Return ``(options, problems)`` of one slot: option name to Option, and messages."""
    every, scanned = _scan()
    problems = [message for where, message in scanned if where in (None, slot)]
    found = {}
    for name, candidates in sorted(every.get(slot, {}).items()):
        if len(candidates) > 1:
            problems.append(duplicate(slot, name, candidates))
            continue
        found[name] = candidates[0]
    return found, problems


def duplicate(slot, name, candidates):
    """Return the message for an option registered more than once, naming each file."""
    where = ', '.join(f'{c.source or c.path} ({c.package})' for c in candidates)
    return f'slot "{slot}": option "{name}" is registered more than once: {where}'


def _scan():
    from ament_index_python.resources import get_resource, get_resources
    options = {}
    problems = []  # (slot or None, message)
    for package in sorted(get_resources(RESOURCE_TYPE)):
        content, prefix = get_resource(RESOURCE_TYPE, package)
        where = os.path.join(prefix, 'share', 'ament_index', 'resource_index', RESOURCE_TYPE,
                             package)
        try:
            table = yaml.safe_load(content) or {}
        except yaml.YAMLError as exc:
            problems.append((None, f'{where}: not YAML: {exc}'))
            continue
        if not isinstance(table, dict):
            problems.append((None, f'{where}: must map slots to options'))
            continue
        share = os.path.join(prefix, 'share', package)
        for slot, entries in table.items():
            slot = str(slot)
            if not isinstance(entries, dict):
                problems.append((slot, f'{where}: slot "{slot}" must map options to charts'))
                continue
            for name, chart in entries.items():
                if str(name) == SPECS:
                    for option in _from_specs(slot, chart, share, package, where, problems):
                        options.setdefault(slot, {}).setdefault(option.name, []).append(option)
                    continue
                path = _chart_path(str(chart), share)
                if isinstance(path, LookupError):
                    problems.append((slot, f'{where}: {slot}/{name}: {path}'))
                    continue
                options.setdefault(slot, {}).setdefault(str(name), []).append(
                    Option(slot, str(name), path, package, None, where))
    return options, problems


def _chart_path(chart, base):
    from statechart_ros.loader import resolve_path
    try:
        return resolve_path(chart) if chart.startswith('package://') \
            else os.path.normpath(os.path.join(base, chart))
    except LookupError as exc:
        return exc


def _from_specs(slot, patterns, share, package, where, problems):
    """Yield the Options of the spec files a ``specs`` entry names."""
    if isinstance(patterns, str):
        patterns = [patterns]
    if not isinstance(patterns, list) or not patterns:
        problems.append((slot, f'{where}: slot "{slot}": {SPECS} must be a glob or a list '
                               'of globs'))
        return
    for pattern in patterns:
        files = sorted(glob.glob(os.path.join(share, str(pattern))))
        if not files:
            problems.append((slot, f'{where}: slot "{slot}": {SPECS} "{pattern}" matches no '
                                   f'file in {share}'))
        for path in files:
            option = read_spec(slot, path, package, problems)
            if option is not None:
                yield option


def read_spec(slot, path, package, problems):
    """Return the Option a spec file describes, or None after adding its problems."""
    def problem(message):
        problems.append((slot, f'{path}: {message}'))

    try:
        with open(path, encoding='utf-8') as f:
            spec = yaml.safe_load(f)
    except (OSError, yaml.YAMLError) as exc:
        problem(f'cannot be read: {exc}')
        return None
    if not isinstance(spec, dict):
        problem('a spec must be a YAML mapping')
        return None
    name = spec.get('name')
    if not isinstance(name, str) or not name:
        problem('a spec needs a "name"')
        return None
    chart = spec.get('chart', SPEC_CHART)
    if not isinstance(chart, str) or not chart:
        problem('"chart" must be a path')
        return None
    chart = _chart_path(chart, os.path.dirname(path))
    if isinstance(chart, LookupError):
        problem(f'chart: {chart}')
        return None
    if not os.path.isfile(chart):
        problem(f'the chart {chart} does not exist')
        return None
    ok = True
    params = spec.get('params')
    if params is not None and not isinstance(params, dict):
        problem('"params" must map names to a type or to {type, default}')
        ok = False
    for pname, value in (params or {}).items() if isinstance(params, dict) else ():
        if not isinstance(pname, str) or not pname.isidentifier():
            problem(f'parameter "{pname}" is not a Python identifier')
            ok = False
        if not (isinstance(value, str) and value) and not isinstance(value, dict):
            problem(f'parameter "{pname}" must be a type name or a mapping with "type" and '
                    '"default"')
            ok = False
    outcomes = spec.get('outcomes')
    if outcomes is not None and not isinstance(outcomes, (str, list)):
        problem('"outcomes" must be a list of statuses')
        ok = False
    if not ok:
        return None
    return Option(slot, name, chart, package, spec, path)
