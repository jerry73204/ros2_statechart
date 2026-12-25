^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Changelog for package statechart_ros
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Forthcoming
-----------
* Fix: an accepted goal of ``ros:action_server`` was aborted when the chart took more than 30 s (``REPLY_TIMEOUT``) to process its event, while the chart went on and ran the job: its client was told ABORTED (with an empty result) of a job the robot then did. A mission chart whose job start waited on two journal fsyncs of a slow disk (11 and 20 s) did so. The goal now waits as long as the chart runs, with one warning past 30 s, and is aborted only if the chart stops first or the worker raises. ``test_node.py``: a goal whose event takes longer than the reply timeout succeeds (fails before the fix).

0.1.11 (2026-12-25)
-------------------
* Fix: ``statechart_node`` died with SIGSEGV at shutdown about once in a hundred stops, more often with traffic. ``StatechartNode.destroy_node`` now destroys the lifecycle state machine, which rclpy's ``LifecycleNode`` leaves alive (Jazzy at least). It held the node's rcl handle, so the node stayed in the ROS graph, its DDS participant and receive threads outlived ``rclpy.shutdown``, and the process exit unloaded the RMW library under a receive thread handling a packet. ``test_destroy_node.py``: the node leaves the graph after ``destroy_node`` (fails before the fix).
* ``statechart_ros.spin.stop_on_signals()`` and ``spin_until_stopped(executor, stop)``: the SIGINT and SIGTERM handling of ``statechart_node`` (a second signal ends the process at once), public for other programs' ``main`` that initialize rclpy with ``SignalHandlerOptions.NO`` and stop in order with ROS still up; ``statechart_node`` uses them.
* The interface check reads action servers and clients by the ``Node`` methods where rclpy has them (Lyrical and later, where ``rclpy.action.graph`` is gone) and by ``rclpy.action.graph`` on Humble, Jazzy and Kilted.

0.1.10 (2026-12-25)
-------------------
* Ordered shutdown: ``statechart_node`` takes SIGINT and SIGTERM itself (``SignalHandlerOptions.NO``; a second signal ends the process at once) and stops with ROS still up, by the new ``statechart_ros.node.shut_down(node, executor)``: the executor keeps spinning while the chart stops, goal cancels get up to 2 s to be confirmed, then the lifecycle shutdown, the executor, the action clients and servers, the node and ROS; exit code 0 in under 5 s. Before, rclpy's handler shut ROS down first: cancels never reached their servers, open goals of ``ros:action_server`` ended with "publisher's context is invalid", and the process exited under the cancel threads and the timers destroying action clients, which crashed some applications with SIGSEGV. If a thread still runs after the stop, ``main`` exits with ``os._exit(0)`` without destroying the node (DESIGN.md section 4, "Shutdown").
* ``statechart_ros.host.finish_teardown(node, timeout)``: waits for a stopped chart's goal cancels (steady time, then they stop waiting) and destroys at once the action clients and servers still waiting to be destroyed; returns the threads still running. ``StatechartNode.destroy_node`` calls it. Cancel threads are started by ``host.start_helper``.
* ``test_shutdown.py``: SIGINT and SIGTERM with a job goal and an action goal open, also with a server that never confirms the cancel (``STATECHART_SHUTDOWN_REPEATS`` repeats each case).

0.1.9 (2026-12-06)
------------------
* Option specs: a slot may register its options by spec files, ``specs: GLOB`` (or a list of globs, relative to the package's share directory) beside the options mapped to charts. A spec is a YAML mapping with ``name``, ``chart`` (default ``chart.scxml`` beside it), ``params`` (a type name or ``{type, default}`` each) and ``outcomes``; other keys are kept for the application. The loader declares a ``<data>`` for each parameter, with its default or ``None``; a chart that declares one itself is an error (rule 11). The spec's outcomes must be among the slot's and the chart's finals among them (rule 5). A spec without a name, a missing chart and a glob without files are errors naming the file; two registrations of one option name both files (FORMAT.md section 5, docs/phases/P10-option-specs.md).
* ``statechart_ros.slots.Option`` gains ``spec`` (the whole mapping, or ``None`` for an option registered by path) and ``source`` (the file that registered it), with ``params``, ``defaults`` and ``outcomes`` read from the spec. ``options_for(slot)`` reports only the problems of that slot.
* FORMAT.md lists rule 10 (chart expressions) with the other validation rules.

0.1.8 (2026-11-01)
------------------
* Slots (``ros:slot``): a state runs the child chart that the datamodel value ``select`` names, from the options installed packages register under ``statechart_slots`` in the ament resource index; the slot's ``outcomes`` are its statuses. Options are resolved and validated with the parent (finals among the outcomes, no inputs of their own); two packages registering one option is an error, a slot without options a warning. The options' states appear under ``STATE/OPTION`` in the structure and the status (FORMAT.md section 5, docs/phases/P9-slots.md).
* ``data`` on ``ros:chart`` and ``ros:slot``: a builder whose dict sets the child's initial datamodel values; a key the child does not declare ends the invoke with an error.

0.1.7 (2026-10-31)
------------------
* The interface of a chart (``statechart_ros.interface``): the topics it subscribes to and publishes, the services and actions it serves and calls, the parameters it sets on other nodes, child charts and user kinds included; written as YAML (``statechart_interface: 1``) and compared, each difference breaking, additive or doc (docs/INTERFACES.md).
* ``InvokeKind.endpoints``: what a use of a kind touches, for the interface; the default pairs the kind's first name and type attributes.
* Every ``ros:`` element accepts an optional ``doc`` attribute.
* Node parameter ``check_interface`` (s, default 5, 0 off): once after activation, a warning for each input topic without a publisher, each called service or action without a server and each node set parameters on that is not running.

0.1.6 (2026-10-28)
------------------
* A refusal again follows the events an event raises, as before 0.1.5: a router that forwards a service request by raising answers with the refusal of what it raised (0.1.5 answered "accepted"). An ignore still counts only for the event that took it.

0.1.5 (2026-10-27)
------------------
* An event's refusal and ignore reasons are its own: an event raised later in the same macrostep and refused or ignored there no longer marks the sent event refused or ignored (``done.invoke`` events that moved the chart on were logged as ignored, and a refused raised event could report the sent one refused).

0.1.4 (2026-10-27)
------------------
* No changes; released with statechart_ros_viewer 0.1.4.

0.1.3 (2026-10-27)
------------------
* No changes; released with statechart_ros_testing 0.1.3.

0.1.2 (2026-10-27)
------------------
* An event a ``ros:ignore`` matched reports its reason as ``ignored`` (``EventResult``, the transition log, the status, ``SendEvent`` replies and reply builders); ``handled`` stays true.
* Diagrams of charts whose transitions cross compound states' borders: the Mermaid output is a flowchart with one subgraph per compound or parallel state (a ``stateDiagram-v2`` moved states out of their parents, and notes inside nested states stopped Mermaid 10); Graphviz no longer fails with "trouble in init_rank" (an edge is clipped at a cluster only when its other end is outside it, and initial-state edges come after the cluster's states).

0.1.1 (2026-10-26)
------------------
* ``ros:on_entry`` / ``ros:on_exit`` ``run="method"``: a model method inside the macrostep, with the state, the event and its data.
* ``ros:refuse`` takes ``cond``; a refusal naming several events refuses each of them (it was reported as handled).
* ``ros:after`` ``delay`` may name a ``<data>`` value (a ``ros:param``).
* ``ros:action_server``: ``result_status`` (succeeded, aborted or canceled, chosen by the model) and ``cancel_waits`` (the chart ends a cancelled goal).
* ``ros:service_server`` event templates with fixed parts, such as ``command.{command}``.

0.1.0 (2026-10-26)
------------------
* First release.
* The ``ros:`` extension of SCXML (namespace ``.../ns/1``): inputs, invokes, outcomes, outputs, timeouts, refusals, child charts; chart expressions.
* Loader and validator (schema, engine checks, types, model names, outcome coverage, every input answered in every configuration).
* Lifecycle node ``statechart_node``: one event queue and worker, invokes on actions, services, topics and child charts, introspection topics, ``run_as_action``.
* Turtlesim example and the tutorial charts.
