"""解释器启动自动加载（sitecustomize 机制）。

作用：规避 Windows + Anaconda 环境下 platform.win32_ver() 通过 WMI(wmic)
查询系统版本时长时间挂起的问题。sqlalchemy 导入时会调用 platform.machine()，
其内部在 Windows 上触发 WMI 查询；当 WMI 服务异常时该调用会阻塞数十秒甚至更久。

此处用 sys.getwindowsversion()（不经过 WMI）提供等价信息。
"""
import sys

if sys.platform == "win32":
    try:
        import platform

        def _fast_win32_ver(*_args, **_kwargs):
            try:
                v = sys.getwindowsversion()
                # 返回 (release, version, csd, ptype)
                return (
                    str(v.major),
                    f"{v.major}.{v.minor}.{v.build}",
                    "",
                    "Multiprocessor Free",
                )
            except Exception:
                return ("", "", "", "")

        platform.win32_ver = _fast_win32_ver

        # 屏蔽底层 WMI 查询：调用方捕获 OSError 后会走快速回退路径
        def _fast_wmi_query(*_args, **_kwargs):
            raise OSError("WMI disabled to avoid blocking")

        platform._wmi_query = _fast_wmi_query
    except Exception:
        pass
