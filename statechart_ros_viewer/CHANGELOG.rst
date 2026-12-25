^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Changelog for package statechart_ros_viewer
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

0.1.11 (2026-12-25)
-------------------
* Ordered shutdown: ``viewer`` takes SIGINT and SIGTERM itself (``SignalHandlerOptions.NO``, ``statechart_ros.spin.stop_on_signals``) and stops the HTTP server and its event streams, then the executor, the node and ROS; exit code 0. Before, rclpy's handler shut ROS down first and the server was stopped afterwards. An event stream now ends within 0.2 s of the stop and closes its connection (it used to wait up to 15 s and keep the connection open); ``ViewerServer.stop`` waits for the server thread and may be called twice.
* ``test_shutdown.py``: SIGINT and SIGTERM with an event stream open: exit code 0 under 5 s, no traceback, the stream ended and the port closed.

0.1.10 (2026-12-25)
-------------------
* No changes; released with statechart_ros 0.1.10.

0.1.9 (2026-12-06)
------------------
* No changes; released with statechart_ros 0.1.9.

0.1.8 (2026-11-01)
------------------
* No changes; released with statechart_ros 0.1.8.

0.1.7 (2026-10-31)
------------------
* No changes; released with statechart_ros 0.1.7.

0.1.6 (2026-10-28)
------------------
* No changes; released with statechart_ros 0.1.6.

0.1.5 (2026-10-27)
------------------
* No changes; released with statechart_ros 0.1.5.

0.1.4 (2026-10-27)
------------------
* Fold a compound or parallel state into one box by double-clicking it; *Expand all*, *Fit*, and a *Notes* switch (off by default above 25 states); remembered per chart in the browser.
* A new transition log when the chart counts from the start again: a bag played again, or a restarted chart node (the log ran on into the new run).

0.1.3 (2026-10-27)
------------------
* No changes; released with statechart_ros_testing 0.1.3.

0.1.2 (2026-10-27)
------------------
* The transition log shows ignored events in grey with their reason; the send form answers ``ignored: <reason>``.

0.1.1 (2026-10-26)
------------------
* No changes; released with statechart_ros 0.1.1.

0.1.0 (2026-10-26)
------------------
* First release.
* Web viewer: diagram with live state, running work, data, transition log with time travel, debug events; dagre 0.8.5 vendored.
