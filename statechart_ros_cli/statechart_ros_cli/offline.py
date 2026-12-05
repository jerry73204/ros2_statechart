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


"""The work of the offline verbs, callable without the ros2 command."""

import sys

from statechart_ros.diagram import render
from statechart_ros.loader import ChartError, load_chart
from statechart_ros.validate import errors, validate


def add_model_path(paths):
    """Make extra directories importable, for models of charts not yet installed."""
    for path in reversed(paths or []):
        if path not in sys.path:
            sys.path.insert(0, path)


def validate_charts(charts, check_types=True, check_model=True, out=None):
    """Validate charts and print the findings; return the number of errors."""
    out = out or sys.stdout
    count = 0
    for chart in charts:
        try:
            spec = load_chart(chart)
        except ChartError as exc:
            for finding in exc.findings:
                print(finding, file=out)
            count += len(exc.findings)
            continue
        except OSError as exc:
            print(f'{chart}: cannot read: {exc}', file=out)
            count += 1
            continue
        findings = validate(spec, check_types=check_types, check_model=check_model)
        for finding in findings:
            print(finding, file=out)
        n = len(errors(findings))
        count += n
        warnings = len(findings) - n
        print(f'{chart}: {"ok" if n == 0 else f"{n} error(s)"}'
              + (f', {warnings} warning(s)' if warnings else ''), file=out)
    return count


FORMATS = {'.svg': 'svg', '.png': 'png', '.pdf': 'pdf', '.dot': 'dot', '.gv': 'dot',
           '.mmd': 'mermaid', '.md': 'md'}


def diagram(chart, fmt=None, output=None):
    """Return the diagram of a chart (bytes for images, str for text formats)."""
    if fmt is None:
        fmt = 'mermaid'
        if output:
            for ext, name in FORMATS.items():
                if output.endswith(ext):
                    fmt = name
    spec = load_chart(chart)
    return render(spec.structure(), fmt)


def export_plain(chart):
    """Return the expanded, extension-free SCXML of a chart."""
    spec = load_chart(chart)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + spec.plain_doc + '\n'


def interface_text(chart, out=None):
    """Return a chart's interface file text; print its warnings to ``out``."""
    from statechart_ros.interface import chart_interface, dump
    out = out or sys.stderr
    iface = chart_interface(chart)
    for w in iface['warnings']:
        print(f'warning: {w}', file=out)
    return dump(iface, chart)


def check_interface(chart, path, out=None):
    """Compare a chart with an interface file; print the changes; return their number."""
    from statechart_ros.interface import chart_interface, compare, load
    out = out or sys.stdout
    changes = compare(load(path), chart_interface(chart))
    for severity, message in changes:
        print(f'{severity}: {message}', file=out)
    if changes:
        print(f'{path} does not match {chart}: regenerate it with `ros2 statechart '
              f'interface {chart} -o {path}`', file=out)
    return len(changes)


def slots_text(slot=None, as_json=False):
    """Return the registered slot options as text (or JSON), and the registration problems."""
    from statechart_ros.slots import duplicate, registered
    options, problems = registered()
    for name in sorted(options):
        for option, candidates in sorted(options[name].items()):
            if len(candidates) > 1 and (not slot or name == slot):
                problems.append(duplicate(name, option, candidates))
    if as_json:
        import json
        table = {name: {option: [{'package': c.package, 'chart': c.path, 'source': c.source,
                                  'spec': c.spec} for c in candidates]
                        for option, candidates in sorted(options[name].items())}
                 for name in sorted(options) if not slot or name == slot}
        if slot and slot not in table:
            table[slot] = {}
        text = json.dumps({'slots': table, 'problems': problems}, indent=2, default=str)
        return text + '\n', problems
    lines = []
    for name in sorted(options):
        if slot and name != slot:
            continue
        lines.append(f'{name}:')
        for option, candidates in sorted(options[name].items()):
            for c in candidates:
                lines.append(f'  {option}: {c.path} ({c.package})')
                if c.spec is None:
                    continue
                lines.append(f'    spec: {c.source}')
                params = ', '.join(_param_text(p, entry) for p, entry in c.params.items())
                lines.append(f'    params: {params or "none"}')
                if c.outcomes is not None:
                    lines.append(f'    outcomes: {" ".join(c.outcomes)}')
    if slot and not any(line == f'{slot}:' for line in lines):
        lines.append(f'{slot}: no options registered')
    lines += [f'problem: {p}' for p in problems]
    return ''.join(line + '\n' for line in lines), problems


def _param_text(name, entry):
    text = f'{name} ({entry.get("type")}'
    if 'default' in entry:
        text += f', default {entry["default"]!r}'
    return text + ')'
