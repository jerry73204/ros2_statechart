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

from setuptools import find_packages, setup

package_name = 'statechart_ros_cli'

setup(
    name=package_name,
    version='0.1.10',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='jerry73204',
    maintainer_email='jerry73204@gmail.com',
    description=(
        'ros2 statechart verbs: validate, diagram, export, interface, slots, list, show, '
        'echo, send.'
    ),
    license='Apache-2.0',
    tests_require=['pytest'],
    extras_require={'test': ['pytest']},
    entry_points={
        'ros2cli.command': [
            'statechart = statechart_ros_cli.command.statechart:StatechartCommand',
        ],
        'statechart_ros_cli.verb': [
            'validate = statechart_ros_cli.verb.validate:ValidateVerb',
            'diagram = statechart_ros_cli.verb.diagram:DiagramVerb',
            'export = statechart_ros_cli.verb.export:ExportVerb',
            'interface = statechart_ros_cli.verb.interface:InterfaceVerb',
            'slots = statechart_ros_cli.verb.slots:SlotsVerb',
            'list = statechart_ros_cli.verb.list:ListVerb',
            'show = statechart_ros_cli.verb.show:ShowVerb',
            'echo = statechart_ros_cli.verb.echo:EchoVerb',
            'send = statechart_ros_cli.verb.send:SendVerb',
        ],
    },
)
