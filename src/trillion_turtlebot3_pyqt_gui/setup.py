from setuptools import setup
import os
from glob import glob
package_name = 'trillion_turtlebot3_pyqt_gui'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    package_data={
        package_name: ['*.ui'],
    },
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'resource'),
            glob('resource/*.ui')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lyn',
    maintainer_email='lyn@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'trillion_turtlebot3_pyqt_gui = trillion_turtlebot3_pyqt_gui.trillion_turtlebot3_pyqt_gui:main',
        ],
    },
)
