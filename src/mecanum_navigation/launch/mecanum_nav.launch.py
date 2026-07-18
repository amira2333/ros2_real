import os
import xacro
from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from nav2_common.launch import RewrittenYaml


def generate_launch_description():

    pkg_nav  = get_package_share_directory('mecanum_navigation')
    pkg_desc = get_package_share_directory('mechanum_description')
    pkg_loc  = get_package_share_directory('mecanum_localization')

    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart    = LaunchConfiguration('autostart')
    params_file  = LaunchConfiguration('params_file')
    map_file     = LaunchConfiguration('map')

    lifecycle_nodes = [
        'map_server',
        'amcl',
        'controller_server',
        'planner_server',
        'behavior_server',
        'bt_navigator',
        'waypoint_follower',
        'smoother_server',
        'velocity_smoother',
    ]

    configured_params = RewrittenYaml(
        source_file=params_file,
        root_key=None,
        param_rewrites={
            'use_sim_time': use_sim_time,
            'autostart':    autostart,
            'yaml_filename': map_file,
        },
        convert_types=True
    )

    amcl_params = RewrittenYaml(
        source_file=os.path.join(pkg_loc, 'config', 'amcl.yaml'),
        root_key=None,
        param_rewrites={
            'use_sim_time': use_sim_time,
            'yaml_filename': map_file,
        },
        convert_types=True
    )

    return LaunchDescription([

        SetEnvironmentVariable('RCUTILS_LOGGING_BUFFERED_STREAM', '1'),

        # CORRECTION : use_sim_time=false pour robot réel
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('autostart',    default_value='true'),
        DeclareLaunchArgument(
            'params_file',
            default_value=os.path.join(pkg_nav, 'config', 'nav2_param.yaml'),
        ),
        DeclareLaunchArgument(
            'map',
            default_value=os.path.join(pkg_loc, 'map', 'map_3x3_mecanum.yaml'),
        ),

        # ── Robot State Publisher ─────────────────────────────
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[
                {'robot_description': xacro.process_file(
                    os.path.join(pkg_desc, 'urdf', 'robots', 'rosmaster_x3.urdf.xacro')
                ).toxml()},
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

        # ── TF statique : laser → laser_frame ────────────────
        # Wael publie /scan avec frame_id='laser_frame' (après correction robot_nav.launch.py)
        # Si frame_id reste 'laser', ce pont TF est nécessaire
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='tf_laser_bridge',
            arguments=['0', '0', '0', '0', '0', '0', 'laser', 'laser_frame'],
            output='screen'
        ),

        # ── EKF — publie /odometry/filtered ──────────────────
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node',
            output='screen',
            parameters=[
                os.path.join(pkg_loc, 'config', 'mecanum_localization.yaml'),
                {'use_sim_time': use_sim_time}
            ]
        ),

        # ── RViz2 ────────────────────────────────────────────
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', os.path.join(pkg_nav, 'config', 'nav2.rviz')],
            parameters=[{'use_sim_time': use_sim_time}],
            output='screen'
        ),

        # ── Map Server ───────────────────────────────────────
        Node(
            package='nav2_map_server',
            executable='map_server',
            name='map_server',
            output='screen',
            parameters=[configured_params]
        ),

        # ── AMCL ─────────────────────────────────────────────
        Node(
            package='nav2_amcl',
            executable='amcl',
            name='amcl',
            output='screen',
            parameters=[amcl_params, {'use_sim_time': use_sim_time}]
        ),

        # ── Nav2 Nodes ───────────────────────────────────────
        Node(
            package='nav2_controller',
            executable='controller_server',
            output='screen',
            parameters=[configured_params],
        ),
        Node(
            package='nav2_planner',
            executable='planner_server',
            output='screen',
            parameters=[configured_params],
        ),
        Node(
            package='nav2_behaviors',
            executable='behavior_server',
            output='screen',
            parameters=[configured_params],
        ),
        Node(
            package='nav2_bt_navigator',
            executable='bt_navigator',
            output='screen',
            parameters=[configured_params],
        ),
        Node(
            package='nav2_waypoint_follower',
            executable='waypoint_follower',
            output='screen',
            parameters=[configured_params],
        ),
        Node(
            package='nav2_smoother',
            executable='smoother_server',
            output='screen',
            parameters=[configured_params],
        ),
        Node(
            package='nav2_velocity_smoother',
            executable='velocity_smoother',
            output='screen',
            parameters=[configured_params],
        ),

        # ── Lifecycle Manager ────────────────────────────────
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_navigation',
            output='screen',
            parameters=[
                {'use_sim_time': use_sim_time},
                {'autostart':    autostart},
                {'node_names':   lifecycle_nodes}
            ]
        ),
    ])