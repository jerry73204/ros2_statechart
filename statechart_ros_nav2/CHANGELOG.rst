^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Changelog for package statechart_ros_nav2
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

0.1.11 (2026-12-25)
-------------------
* ``fake_battery`` takes SIGINT and SIGTERM itself and destroys its node before ROS shuts down, like ``statechart_node``.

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
* The Nav2 kinds declare their endpoints (the action server, the lifecycle managers' ``is_active`` services) for the chart's interface.

0.1.6 (2026-10-28)
------------------
* No changes; released with statechart_ros 0.1.6.

0.1.5 (2026-10-27)
------------------
* No changes; released with statechart_ros 0.1.5.

0.1.4 (2026-10-27)
------------------
* No changes; released with statechart_ros_viewer 0.1.4.

0.1.3 (2026-10-27)
------------------
* No changes; released with statechart_ros_testing 0.1.3.

0.1.2 (2026-10-27)
------------------
* No changes; released with statechart_ros 0.1.2.

0.1.1 (2026-10-26)
------------------
* No changes; released with statechart_ros 0.1.1.

0.1.0 (2026-10-26)
------------------
* First release.
* Nav2 invoke kinds (navigate, through poses, waypoints, spin, back up, wait, dock, undock, active), error-code names, named poses; the patrol example on Nav2's loopback simulation.
