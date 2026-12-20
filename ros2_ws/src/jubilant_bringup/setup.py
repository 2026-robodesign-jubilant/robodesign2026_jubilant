from glob import glob

from setuptools import find_packages, setup

package_name = 'jubilant_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/trees', glob('trees/*.xml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='YamamotoSoya',
    maintainer_email='arukahole137@gmail.com',
    description='Team Jubilant bringup (robot, D435, skills and behavior trees)',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'bringup_check = jubilant_bringup.bringup_check:main',
            'bt_inputs = jubilant_bringup.bt_inputs:main',
            'sim_stand_ins = jubilant_bringup.sim_stand_ins:main',
        ],
    },
)
