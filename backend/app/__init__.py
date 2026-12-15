"""FastAPI 应用包。

包入口最先执行的代码：规避 Windows(Anaconda) 下 platform.win32_ver()
通过 WMI 查询系统版本导致 import sqlalchemy 长时间挂起的问题。
sqlalchemy 导入链（util/compat.py → platform.machine → win32_ver → WMI）
会在 WMI 服务异常时阻塞，这里用 sys.getwindowsversion() 提供等价信息。
"""
import sys

if sys.platform == "win32":
    try:
        import platform

        def _fast_win32_ver(*_args, **_kwargs):
            try:
                v = sys.getwindowsversion()
                return (
                    str(v.major),
                    f"{v.major}.{v.minor}.{v.build}",
                    "",
                    "Multiprocessor Free",
                )
            except Exception:
                return ("", "", "", "")

        platform.win32_ver = _fast_win32_ver

        def _fast_wmi_query(*_args, **_kwargs):
            # 平台模块的调用方会捕获 OSError 并回退到
            # getwindowsversion/注册表/环境变量等快速路径
            raise OSError("WMI disabled to avoid blocking")

        platform._wmi_query = _fast_wmi_query
    except Exception:
        pass
