"""Simple Executor - 简单任务执行器

执行简单工具调用，如列出文件、查看目录等
"""

import re
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    result: str
    total_steps: int
    error: Optional[str] = None


class SimpleExecutor:
    """简单任务执行器
    
    执行一次工具调用，无需 LLM 参与
    """
    
    def __init__(self, workspace_tools, file_tools, shell_executor):
        """初始化
        
        Args:
            workspace_tools: 工作区工具
            file_tools: 文件工具
            shell_executor: Shell 执行器
        """
        self.workspace_tools = workspace_tools
        self.file_tools = file_tools
        self.shell_executor = shell_executor
    
    def run(self, task: str) -> TaskResult:
        """执行简单任务
        
        Args:
            task: 任务描述
            
        Returns:
            执行结果
        """
        task_lower = task.lower()
        
        try:
            # 1. 查看当前时间（优先级最高，避免和"查看目录"混淆）
            if any(kw in task_lower for kw in ['当前时间', '现在时间', 'datetime']) and '时间' in task:
                return self._handle_datetime()
            
            # 2. 查看当前路径
            if any(kw in task_lower for kw in ['当前路径', '当前目录', 'pwd', 'current path', 'where']):
                return self._handle_pwd()
            
            # 3. 查看系统信息
            if any(kw in task_lower for kw in ['系统信息', '系统版本', 'systeminfo', 'system info', 'os info']):
                return self._handle_system_info()
            
            # 4. 查看磁盘空间
            if any(kw in task_lower for kw in ['磁盘空间', '硬盘空间', 'disk free', 'disk space']):
                return self._handle_disk_space()
            
            # 5. 查看IP地址
            if any(kw in task_lower for kw in ['ip地址', 'ipconfig', 'ifconfig', 'network']):
                return self._handle_ip_address()
            
            # 6. 列出/查看目录
            if any(kw in task_lower for kw in ['列出', '查看', '显示', '目录', 'list', 'show', 'directory']):
                return self._handle_list_directory(task)
            
            # 7. 读取文件
            if any(kw in task_lower for kw in ['读取', '打开', 'read', 'open']) and '文件' in task:
                return self._handle_read_file(task)
            
            # 8. 查找文件（按类型）
            if 'csv' in task_lower:
                return self._handle_find_files('*.csv', 'CSV')
            if 'txt' in task_lower:
                return self._handle_find_files('*.txt', 'TXT')
            if 'json' in task_lower:
                return self._handle_find_files('*.json', 'JSON')
            if 'py' in task_lower or 'python' in task_lower:
                return self._handle_find_files('*.py', 'Python')
            
            # 4. 通用查找文件
            if any(kw in task_lower for kw in ['查找', '搜索', 'find', 'search']) and '文件' in task:
                return self._handle_find_files('*.*', '所有')
            
            # 5. 重命名/改名
            if any(kw in task_lower for kw in ['重命名', '改名', 'rename', 'mv', 'move']) and '文件' in task:
                return self._handle_rename_file(task)
            
            # 6. 复制文件
            if any(kw in task_lower for kw in ['复制', '拷贝', 'copy', 'cp']) and '文件' in task:
                return self._handle_copy_file(task)
            
            # 7. 移动文件
            if any(kw in task_lower for kw in ['移动', 'move', 'mv']) and '文件' in task:
                return self._handle_move_file(task)
            
            # 8. 删除文件
            if any(kw in task_lower for kw in ['删除', 'remove', 'delete', 'rm', 'del']) and '文件' in task:
                return self._handle_delete_file(task)
            
            # 9. 创建目录
            if any(kw in task_lower for kw in ['创建目录', '新建目录', 'mkdir', 'mkdirs', 'make dir']):
                return self._handle_mkdir(task)
            
            # 10. 删除目录
            if any(kw in task_lower for kw in ['删除目录', '移除目录', 'rmdir', 'remove dir']):
                return self._handle_rmdir(task)
            
            # 11. 查看当前路径
            if any(kw in task_lower for kw in ['当前路径', '当前目录', 'pwd', 'current path', 'where']):
                return self._handle_pwd()
            
            # 12. 查看当前时间
            if any(kw in task_lower for kw in ['当前时间', '现在时间', '时间', 'date', 'time', 'datetime']):
                return self._handle_datetime()
            
            # 13. 查看系统信息
            if any(kw in task_lower for kw in ['系统信息', '系统版本', 'systeminfo', 'system info', 'os info']):
                return self._handle_system_info()
            
            # 14. 查看磁盘空间
            if any(kw in task_lower for kw in ['磁盘空间', '硬盘空间', '空间', 'df', 'disk free', 'disk space']):
                return self._handle_disk_space()
            
            # 15. 查看IP地址
            if any(kw in task_lower for kw in ['ip地址', 'ip', '网络地址', 'ipconfig', 'ifconfig', 'network']):
                return self._handle_ip_address()
            
            # 16. Ping测试
            if any(kw in task_lower for kw in ['ping', '测试连接', '连通性', '网络测试']):
                return self._handle_ping(task)
            
            # 17. 压缩文件
            if any(kw in task_lower for kw in ['压缩', '打包', 'zip', 'archive', 'compress']):
                return self._handle_zip(task)
            
            # 18. 解压文件
            if any(kw in task_lower for kw in ['解压', '解包', 'unzip', 'extract', 'decompress']):
                return self._handle_unzip(task)
            
            # 无法识别
            return TaskResult(
                success=False,
                result="",
                total_steps=0,
                error="无法识别的简单任务"
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"执行失败: {e}"
            )
    
    def _handle_list_directory(self, task: str) -> TaskResult:
        """处理列出目录"""
        # 提取路径（如果有）
        path = self._extract_path(task) or ""
        
        try:
            files = self.workspace_tools.list_files(path)
            
            if not files:
                return TaskResult(
                    success=True,
                    result=f"目录 '{path or 'workspace'}' 为空",
                    total_steps=1
                )
            
            result_lines = [f"📁 {path or 'workspace'}/"]
            for f in files:
                icon = "📁" if f['type'] == 'directory' else "📄"
                size_info = f" ({f['size']} bytes)" if f['size'] else ""
                result_lines.append(f"  {icon} {f['name']}{size_info}")
            
            return TaskResult(
                success=True,
                result="\n".join(result_lines),
                total_steps=1
            )
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"无法列出目录: {e}"
            )
    
    def _handle_read_file(self, task: str) -> TaskResult:
        """处理读取文件"""
        path = self._extract_path(task)
        
        if not path:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error="未指定文件路径"
            )
        
        try:
            content = self.file_tools.read_file(path)
            
            # 截断长内容
            if len(content) > 2000:
                content = content[:2000] + "\n... (内容已截断)"
            
            return TaskResult(
                success=True,
                result=f"📄 文件: {path}\n\n{content}",
                total_steps=1
            )
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"无法读取文件: {e}"
            )
    
    def _handle_find_files(self, pattern: str, file_type: str) -> TaskResult:
        """处理查找文件"""
        try:
            # 使用 shell 命令查找
            cmd = f'dir /s /b {pattern}'
            result = self.shell_executor.execute(cmd)
            
            if result.returncode != 0 or not result.stdout:
                return TaskResult(
                    success=True,
                    result=f"未找到{file_type}文件",
                    total_steps=1
                )
            
            files = [line.strip() for line in result.stdout.split('\n') if line.strip()]
            
            if not files:
                return TaskResult(
                    success=True,
                    result=f"未找到{file_type}文件",
                    total_steps=1
                )
            
            result_lines = [f"找到 {len(files)} 个{file_type}文件:"]
            for i, f in enumerate(files[:20], 1):  # 最多显示20个
                # 提取相对路径
                rel_path = f.replace('D:\\Dev\\MiniClaw\\MiniClaw\\workspace\\', '')
                result_lines.append(f"{i}. {rel_path}")
            
            if len(files) > 20:
                result_lines.append(f"... 还有 {len(files) - 20} 个文件")
            
            return TaskResult(
                success=True,
                result="\n".join(result_lines),
                total_steps=1
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"查找失败: {e}"
            )
    
    def _handle_rename_file(self, task: str) -> TaskResult:
        """处理重命名文件"""
        paths = self._extract_two_paths(task)
        if not paths or len(paths) < 2:
            return TaskResult(success=False, result="", total_steps=1, error="需要指定原文件名和新文件名")
        
        old_path, new_path = paths[0], paths[1]
        try:
            import os
            os.rename(old_path, new_path)
            return TaskResult(success=True, result=f"✅ 文件已重命名: {old_path} → {new_path}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"重命名失败: {e}")
    
    def _handle_copy_file(self, task: str) -> TaskResult:
        """处理复制文件"""
        paths = self._extract_two_paths(task)
        if not paths or len(paths) < 2:
            return TaskResult(success=False, result="", total_steps=1, error="需要指定源文件和目标路径")
        
        src, dst = paths[0], paths[1]
        try:
            import shutil
            shutil.copy2(src, dst)
            return TaskResult(success=True, result=f"✅ 文件已复制: {src} → {dst}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"复制失败: {e}")
    
    def _handle_move_file(self, task: str) -> TaskResult:
        """处理移动文件"""
        paths = self._extract_two_paths(task)
        if not paths or len(paths) < 2:
            return TaskResult(success=False, result="", total_steps=1, error="需要指定源文件和目标路径")
        
        src, dst = paths[0], paths[1]
        try:
            import shutil
            shutil.move(src, dst)
            return TaskResult(success=True, result=f"✅ 文件已移动: {src} → {dst}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"移动失败: {e}")
    
    def _handle_delete_file(self, task: str) -> TaskResult:
        """处理删除文件"""
        path = self._extract_path(task)
        if not path:
            return TaskResult(success=False, result="", total_steps=1, error="未指定文件路径")
        
        try:
            import os
            os.remove(path)
            return TaskResult(success=True, result=f"✅ 文件已删除: {path}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"删除失败: {e}")
    
    def _handle_mkdir(self, task: str) -> TaskResult:
        """处理创建目录"""
        path = self._extract_path(task)
        if not path:
            return TaskResult(success=False, result="", total_steps=1, error="未指定目录名")
        
        try:
            import os
            os.makedirs(path, exist_ok=True)
            return TaskResult(success=True, result=f"✅ 目录已创建: {path}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"创建目录失败: {e}")
    
    def _handle_rmdir(self, task: str) -> TaskResult:
        """处理删除目录"""
        path = self._extract_path(task)
        if not path:
            return TaskResult(success=False, result="", total_steps=1, error="未指定目录名")
        
        try:
            import shutil
            shutil.rmtree(path)
            return TaskResult(success=True, result=f"✅ 目录已删除: {path}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"删除目录失败: {e}")
    
    def _handle_pwd(self) -> TaskResult:
        """处理查看当前路径"""
        import os
        cwd = os.getcwd()
        return TaskResult(success=True, result=f"📍 当前路径: {cwd}", total_steps=1)
    
    def _handle_datetime(self) -> TaskResult:
        """处理查看当前时间"""
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return TaskResult(success=True, result=f"🕐 当前时间: {now}", total_steps=1)
    
    def _handle_system_info(self) -> TaskResult:
        """处理查看系统信息"""
        import platform
        info = f"""💻 系统信息:
操作系统: {platform.system()} {platform.release()}
版本: {platform.version()}
机器: {platform.machine()}
处理器: {platform.processor()}
Python版本: {platform.python_version()}"""
        return TaskResult(success=True, result=info, total_steps=1)
    
    def _handle_disk_space(self) -> TaskResult:
        """处理查看磁盘空间"""
        import shutil
        total, used, free = shutil.disk_usage(".")
        result = f"""💾 磁盘空间:
总空间: {total // (2**30)} GB
已使用: {used // (2**30)} GB
可用空间: {free // (2**30)} GB
使用率: {used/total*100:.1f}%"""
        return TaskResult(success=True, result=result, total_steps=1)
    
    def _handle_ip_address(self) -> TaskResult:
        """处理查看IP地址"""
        import socket
        try:
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            result = f"""🌐 网络信息:
主机名: {hostname}
IP地址: {ip}"""
            return TaskResult(success=True, result=result, total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"获取IP失败: {e}")
    
    def _handle_ping(self, task: str) -> TaskResult:
        """处理Ping测试"""
        # 提取目标地址
        import re
        match = re.search(r'ping\s+(\S+)', task, re.IGNORECASE)
        if not match:
            return TaskResult(success=False, result="", total_steps=1, error="请指定ping目标，如: ping google.com")
        
        target = match.group(1)
        try:
            result = self.shell_executor.execute(f"ping -n 4 {target}")
            output = result.stdout if result.returncode == 0 else result.stderr
            return TaskResult(success=result.returncode == 0, result=output, total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"Ping失败: {e}")
    
    def _handle_zip(self, task: str) -> TaskResult:
        """处理压缩文件"""
        import zipfile
        import os
        
        paths = self._extract_paths(task)
        if len(paths) < 2:
            return TaskResult(success=False, result="", total_steps=1, error="需要指定压缩包名和要压缩的文件")
        
        zip_path = paths[0] if paths[0].endswith('.zip') else paths[0] + '.zip'
        files_to_zip = paths[1:]
        
        try:
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for file in files_to_zip:
                    if os.path.exists(file):
                        zf.write(file, os.path.basename(file))
            return TaskResult(success=True, result=f"✅ 已创建压缩包: {zip_path}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"压缩失败: {e}")
    
    def _handle_unzip(self, task: str) -> TaskResult:
        """处理解压文件"""
        import zipfile
        import os
        
        path = self._extract_path(task)
        if not path or not path.endswith('.zip'):
            return TaskResult(success=False, result="", total_steps=1, error="请指定zip文件路径")
        
        try:
            extract_dir = path.replace('.zip', '')
            with zipfile.ZipFile(path, 'r') as zf:
                zf.extractall(extract_dir)
            return TaskResult(success=True, result=f"✅ 已解压到: {extract_dir}", total_steps=1)
        except Exception as e:
            return TaskResult(success=False, result="", total_steps=1, error=f"解压失败: {e}")
    
    def _extract_path(self, task: str) -> Optional[str]:
        """从任务描述中提取路径"""
        # 匹配引号中的路径
        import re
        match = re.search(r'["\']([^"\']+)["\']', task)
        if match:
            return match.group(1)
        
        # 匹配路径模式（如 data/file.txt）
        match = re.search(r'[\w\-]+/[\w\-]+\.?\w*', task)
        if match:
            return match.group(0)
        
        return None
    
    def _extract_two_paths(self, task: str) -> list:
        """提取两个路径（用于重命名、复制、移动）"""
        import re
        # 匹配所有路径
        paths = re.findall(r'["\']([^"\']+)["\']|[\w\-]+/[\w\-]+\.?\w*', task)
        # 过滤空字符串
        return [p for p in paths if p]
    
    def _extract_paths(self, task: str) -> list:
        """提取多个路径"""
        import re
        paths = re.findall(r'["\']([^"\']+)["\']|[\w\-]+/[\w\-]+\.?\w*', task)
        return [p for p in paths if p]
