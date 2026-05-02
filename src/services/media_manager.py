"""
媒体文件管理模块

管理朋友圈多媒体文件的下载、增量更新和清理
"""

import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Set, Optional
from datetime import datetime
import logging

from utils.adb import ADB
from models.moment import MediaInfo, MediaType

logger = logging.getLogger(__name__)


class MediaManager:
    """媒体文件管理器"""

    # 手机端媒体目录
    PHONE_MEDIA_DIR = '/sdcard/DCIM/WeChatTask'

    # 本地媒体目录
    LOCAL_MEDIA_DIR = 'data/media'

    # 支持的图片扩展名
    IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}

    # 支持的视频扩展名
    VIDEO_EXTS = {'.mp4', '.mov', '.avi', '.mkv'}

    def __init__(self, adb: ADB):
        """
        初始化媒体管理器

        Args:
            adb: ADB 实例
        """
        self.adb = adb
        self.local_base = Path(self.LOCAL_MEDIA_DIR)
        self.local_base.mkdir(parents=True, exist_ok=True)

    def download_media(self, task_id: str, remote_dir: str = PHONE_MEDIA_DIR) -> List[MediaInfo]:
        """
        下载指定任务的多媒体文件

        Args:
            task_id: 任务ID（文件夹名称）
            remote_dir: 手机端媒体根目录

        Returns:
            下载的媒体信息列表
        """
        remote_path = f"{remote_dir}/{task_id}"
        local_path = self.local_base / task_id

        logger.info(f"下载媒体: {remote_path} -> {local_path}")

        # 检查远程目录是否存在
        if not self.adb.shell_exists(remote_path):
            logger.warning(f"远程目录不存在: {remote_path}")
            return []

        # 获取远程文件列表
        files = self._get_remote_files(remote_path)
        if not files:
            logger.warning(f"远程目录为空: {remote_path}")
            return []

        # 创建本地目录
        local_path.mkdir(parents=True, exist_ok=True)

        # 下载文件
        media_list = []
        for filename in files:
            remote_file = f"{remote_path}/{filename}"
            local_file = local_path / filename

            # 检查是否需要下载（增量更新）
            if self._need_download(remote_file, local_file):
                success = self.adb.pull(remote_file, str(local_file))
                if success:
                    logger.info(f"下载成功: {filename}")
                else:
                    logger.error(f"下载失败: {filename}")
            else:
                logger.info(f"跳过（文件一致）: {filename}")

            # 判断媒体类型
            ext = Path(filename).suffix.lower()
            media_type = MediaType.VIDEO if ext in self.VIDEO_EXTS else MediaType.IMAGE

            media_list.append(MediaInfo(
                type=media_type,
                local_path=str(local_file),
                remote_name=filename
            ))

        return media_list

    def _get_remote_files(self, remote_dir: str) -> List[str]:
        """
        获取远程目录中的文件列表

        Args:
            remote_dir: 远程目录路径

        Returns:
            文件名列表
        """
        files = self.adb.shell_ls(remote_dir)
        # 过滤掉目录和隐藏文件
        return [f for f in files if f and not f.startswith('.')]

    def _need_download(self, remote_file: str, local_file: Path) -> bool:
        """
        检查是否需要下载（文件不存在或内容不一致）

        Args:
            remote_file: 远程文件路径
            local_file: 本地文件路径

        Returns:
            是否需要下载
        """
        # 本地文件不存在，需要下载
        if not local_file.exists():
            return True

        # 文件存在，检查大小是否一致
        # 注意：ADB pull 不会检查 hash，直接比较大小
        try:
            remote_size = self._get_remote_file_size(remote_file)
            local_size = local_file.stat().st_size

            if remote_size != local_size:
                logger.info(f"文件大小不一致: {remote_file} (remote={remote_size}, local={local_size})")
                return True
        except Exception as e:
            logger.warning(f"检查文件大小失败: {e}")
            # 保守起见，假设需要下载
            return True

        return False

    def _get_remote_file_size(self, remote_file: str) -> int:
        """
        获取远程文件大小

        Args:
            remote_file: 远程文件路径

        Returns:
            文件大小（字节）
        """
        try:
            result = self.adb.shell(f"stat -c %s {remote_file}")
            return int(result.strip())
        except:
            return 0

    def cleanup_invalid_folders(self, valid_task_ids: Set[str]) -> Dict[str, any]:
        """
        清理无效的媒体文件夹

        删除本地存在但任务列表中不存在的文件夹

        Args:
            valid_task_ids: 有效的任务ID集合

        Returns:
            清理统计信息
        """
        logger.info("开始清理无效媒体文件夹...")

        stats = {
            'checked': 0,
            'deleted': 0,
            'deleted_size': 0,
            'errors': 0
        }

        if not self.local_base.exists():
            return stats

        # 遍历本地媒体目录
        for folder in self.local_base.iterdir():
            if not folder.is_dir():
                continue

            stats['checked'] += 1
            folder_name = folder.name

            # 检查是否在有效任务ID列表中
            if folder_name not in valid_task_ids:
                # 计算文件夹大小
                folder_size = sum(f.stat().st_size for f in folder.rglob('*') if f.is_file())

                # 删除文件夹
                try:
                    import shutil
                    shutil.rmtree(folder)
                    stats['deleted'] += 1
                    stats['deleted_size'] += folder_size
                    logger.info(f"删除无效文件夹: {folder_name} ({folder_size} bytes)")
                except Exception as e:
                    logger.error(f"删除文件夹失败: {folder_name}, {e}")
                    stats['errors'] += 1

        logger.info(f"清理完成: 检查了 {stats['checked']} 个文件夹，删除了 {stats['deleted']} 个，释放 {stats['deleted_size']} bytes")
        return stats

    def get_local_media_info(self, task_id: str) -> Optional[Dict]:
        """
        获取本地媒体信息

        Args:
            task_id: 任务ID

        Returns:
            媒体信息字典，包含 files 和 total_size
        """
        local_path = self.local_base / task_id

        if not local_path.exists():
            return None

        files = []
        total_size = 0

        for f in local_path.iterdir():
            if f.is_file():
                size = f.stat().st_size
                files.append({
                    'name': f.name,
                    'size': size,
                    'type': 'video' if f.suffix.lower() in self.VIDEO_EXTS else 'image'
                })
                total_size += size

        return {
            'task_id': task_id,
            'folder': str(local_path),
            'files': files,
            'file_count': len(files),
            'total_size': total_size
        }

    def list_all_local_media(self) -> List[Dict]:
        """
        列出所有本地媒体

        Returns:
            媒体信息列表
        """
        result = []

        if not self.local_base.exists():
            return result

        for folder in self.local_base.iterdir():
            if folder.is_dir():
                info = self.get_local_media_info(folder.name)
                if info:
                    result.append(info)

        return result

    def ensure_phone_directory(self, task_id: str) -> str:
        """
        确保手机端目录存在

        Args:
            task_id: 任务ID

        Returns:
            创建的目录路径
        """
        remote_path = f"{self.PHONE_MEDIA_DIR}/{task_id}"
        self.adb.shell_mkdir(remote_path)
        return remote_path

    def push_media_to_phone(self, local_file: Path, task_id: str) -> bool:
        """
        推送本地媒体到手机

        Args:
            local_file: 本地文件路径
            task_id: 任务ID

        Returns:
            是否成功
        """
        if not local_file.exists():
            logger.error(f"本地文件不存在: {local_file}")
            return False

        # 确保目录存在
        remote_dir = self.ensure_phone_directory(task_id)

        # 推送文件
        remote_path = f"{remote_dir}/{local_file.name}"
        return self.adb.push(str(local_file), remote_path)

    def get_media_hash(self, file_path: Path) -> str:
        """
        计算文件 MD5 hash

        Args:
            file_path: 文件路径

        Returns:
            MD5 hash 字符串
        """
        if not file_path.exists():
            return ""

        md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                md5.update(chunk)
        return md5.hexdigest()


def sync_media_for_task(adb: ADB, task_id: str, force: bool = False) -> List[MediaInfo]:
    """
    便捷函数：为指定任务同步媒体文件

    Args:
        adb: ADB 实例
        task_id: 任务ID
        force: 是否强制重新下载

    Returns:
        媒体信息列表
    """
    manager = MediaManager(adb)
    return manager.download_media(task_id)


def cleanup_all_invalid_media(adb: ADB, valid_task_ids: List[str]) -> Dict[str, any]:
    """
    便捷函数：清理所有无效媒体

    Args:
        adb: ADB 实例
        valid_task_ids: 有效的任务ID列表

    Returns:
        清理统计信息
    """
    manager = MediaManager(adb)
    return manager.cleanup_invalid_folders(set(valid_task_ids))


if __name__ == "__main__":
    # 测试
    from utils.adb import get_default_device

    adb = get_default_device()
    if adb is None:
        print("无法获取 ADB 设备")
        exit(1)

    manager = MediaManager(adb)

    # 列出本地媒体
    print("本地媒体列表:")
    for info in manager.list_all_local_media():
        print(f"  {info['task_id']}: {info['file_count']} 个文件, {info['total_size']} bytes")