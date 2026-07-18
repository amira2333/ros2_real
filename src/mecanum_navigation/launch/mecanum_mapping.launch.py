import os
import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():

    pkg_nav  = get_package_share_directory('mecanum_navigation')
    pkg_desc = get_package_share_directory('mechanum_description')
    pkg_loc  = get_package_share_directory('mecanum_localization')

    use_sim_time = LaunchConfiguration('use_sim_time')

    robot_description = xacro.process_file(
        os.path.join(pkg_desc, 'urdf', 'robots', 'rosmaster_x3.urdf.xacro')
    ).toxml()

    return LaunchDescription([

        SetEnvironmentVariable('RCUTILS_LOGGING_BUFFERED_STREAM', '1'),

        DeclareLaunchArgument('use_sim_time', default_value='false'),

        # ── Robot State Publisher ─────────────────────────────
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[
                {'robot_description': robot_description},
                {'use_sim_time': use_sim_time}
            ]
        ),

        # ── Joint State Publisher ─────────────────────────────
        Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
            name='joint_state_publisher',
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}]
        ),

        # ── TF bridge : laser (wael) → laser_frame (URDF) ────
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='tf_laser_bridge',
            arguments=['0', '0', '0', '0', '0', '0', 'laser', 'laser_frame'],
            output='screen'
        ),

        # ── RViz2 ────────────────────────────────────────────
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', os.path.join(pkg_nav, 'config', 'nav2.rviz')],
            parameters=[{'use_sim_time': use_sim_time}],
            output='screen'
        ),

        # ── SLAM Toolbox ──────────────────────────────────────
        Node(
            package='slam_toolbox',
            executable='async_slam_toolbox_node',
            name='slam_toolbox',
            output='screen',
            parameters=[
                os.path.join(pkg_loc, 'config', 'slam_params.yaml'),
                {'use_sim_time': use_sim_time}
            ]
        ),
    ])
