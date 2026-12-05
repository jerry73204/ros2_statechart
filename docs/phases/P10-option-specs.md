# P10: Option specs

Status: done (2026-12-06), released in 0.1.9.

## Goal

A slot's option is described in one file, and nothing about it is repeated
elsewhere. Today (P9) a package registers an option as a name mapped to a
chart path. The option's inputs are then the chart's `<data>`
declarations. Its outcomes are its top-level finals. An application that
keeps its own description of the option (its parameters, its policy, its
documentation) holds a second copy of the same names, kept in step by
hand.

The use that motivates it: a robot's mission runs a job step by step, and
each kind of step is an option of the mission's `step` slot. The
application describes each step kind in a YAML file: its parameters and
outcomes, plus the application's own fields (how a pause reaches it, which
resources it claims). That file should be the only place where the step
kind is described. ros2_statechart reads the keys it knows, and the
application reads the same file for the rest.

## Delivers

- **Specs in the registration.** A slot in
  `share/ament_index/resource_index/statechart_slots/<package>` may name
  spec files by a glob relative to the package's share directory, instead
  of options mapped to charts:

  ```yaml
  step:
    specs: actions/*/action.yaml
  ```

  Each spec file is a YAML mapping. ros2_statechart reads four keys and
  keeps the others:

  | Key | Meaning |
  |---|---|
  | `name` | the option's name (what `select` matches) |
  | `chart` | optional; the chart, relative to the spec; default `chart.scxml` beside it |
  | `params` | optional; a mapping from input name to a type name or to `{type, default}`; becomes the option's initial datamodel |
  | `outcomes` | optional; the option's statuses; each must be among the slot's `outcomes`, and the chart's top-level finals must be among them |

  Both forms can be used in one file, and a slot's options may come from
  both.
- **Inputs declared once.** The loader adds a `<data>` for each parameter
  that the chart does not declare: the default if one is given, `None`
  otherwise. A chart that declares a `<data>` with a parameter's name is
  an error (rule 11, new; rule 10 was already the check of chart
  expressions, now listed with the others): the spec is the source. The `data` builder's
  keys are checked against the parameters and the chart's own `<data>`, as
  now.
- **Validation.**
  - rule 5 applies to the spec's `outcomes`: the slot's outcomes cover
    them, and they cover the chart's finals;
  - a spec without `name`, or whose chart is missing, is an error naming
    the file;
  - two specs with the same name in one slot are an error naming both
    files, as for P9's duplicate options.
- **API and CLI.**
  - `statechart_ros.slots.options_for(slot)` returns each `Option` with a
    new field `spec`: the whole mapping, unknown keys included, or `None`
    for an option registered by path. An application then reads its own
    fields from the same file, without a second index.
  - `ros2 statechart slots [SLOT]` prints each option's parameters and
    outcomes; `--json` prints the whole specs.
- **Documents.** FORMAT.md's section on slots gains the spec form and rule
  11, and its slot example is given as a spec too. No tutorial covers slots
  yet, so there is no tutorial step to convert.

## Checks

- Unit tests:
  - a spec registered by glob is an option, with its chart beside it or
    named;
  - parameters become the option's datamodel, defaults included;
  - a chart repeating a parameter as `<data>` is reported (rule 11);
  - outcomes outside the slot's, and finals outside the spec's, are
    reported;
  - duplicate names across two packages are reported;
  - unknown keys come back through `options_for`;
  - both registration forms in one file.
- A node test: a slot whose option comes from a spec, with `autoforward`:
  an event forwarded to the option ends it in a final whose `<donedata>`
  comes back as the outcome's data (the hold-with-checkpoint pattern).
- `ros2 statechart slots --json` on the test resources.

## Leaves out

- A schema for the application's keys: the application validates its own
  fields.
- Specs for `ros:chart` children outside slots: a child chart's inputs are
  its parent's business, written in the parent.
- Generating charts from specs.
