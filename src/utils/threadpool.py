"""
线程池组件
支持:
- 并发任务提交
- 批量任务执行
- 结果获取
"""

import concurrent.futures
from typing import Callable, List, Any, Optional
from functools import wraps


class ThreadPool:
    """线程池管理器"""

    def __init__(self, max_workers: int = 10):
        """
        初始化线程池

        Args:
            max_workers: 最大工作线程数，默认为 10
        """
        self.max_workers = max_workers
        self._executor: Optional[concurrent.futures.ThreadPoolExecutor] = None

    def _get_executor(self) -> concurrent.futures.ThreadPoolExecutor:
        """获取或创建 executor"""
        if self._executor is None:
            self._executor = concurrent.futures.ThreadPoolExecutor(
                max_workers=self.max_workers,
                thread_name_prefix="WeChatPool-"
            )
        return self._executor

    def submit(self, fn: Callable, *args, **kwargs) -> concurrent.futures.Future:
        """
        提交单个任务

        Args:
            fn: 要执行的函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            Future 对象

        Example:
            pool = ThreadPool()
            future = pool.submit(my_function, arg1, arg2)
            result = future.result()
        """
        return self._get_executor().submit(fn, *args, **kwargs)

    def map(self, fn: Callable, iterable: List[Any]) -> List[Any]:
        """
        批量提交任务并返回结果列表

        Args:
            fn: 要执行的函数
            iterable: 参数列表

        Returns:
            结果列表

        Example:
            pool = ThreadPool()
            results = pool.map(my_function, [arg1, arg2, arg3])
        """
        return list(self._get_executor().map(fn, iterable))

    def submit_and_wait(self, fn: Callable, *args, **kwargs) -> Any:
        """
        提交任务并等待结果

        Args:
            fn: 要执行的函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            函数执行结果
        """
        future = self.submit(fn, *args, **kwargs)
        return future.result()

    def shutdown(self, wait: bool = True) -> None:
        """
        关闭线程池

        Args:
            wait: 是否等待所有任务完成
        """
        if self._executor is not None:
            self._executor.shutdown(wait=wait)
            self._executor = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()


# 全局默认线程池实例
_default_pool: Optional[ThreadPool] = None


def get_default_pool(max_workers: int = 10) -> ThreadPool:
    """
    获取全局默认线程池实例

    Args:
        max_workers: 最大工作线程数

    Returns:
        线程池实例
    """
    global _default_pool
    if _default_pool is None:
        _default_pool = ThreadPool(max_workers=max_workers)
    return _default_pool


def submit_task(fn: Callable, *args, **kwargs) -> concurrent.futures.Future:
    """
    便捷函数: 使用默认线程池提交任务

    Args:
        fn: 要执行的函数
        *args: 位置参数
        **kwargs: 关键字参数

    Returns:
        Future 对象
    """
    return get_default_pool().submit(fn, *args, **kwargs)


def execute_async(func: Callable) -> Callable:
    """
    装饰器: 将函数异步执行

    Args:
        func: 要异步执行的函数

    Returns:
        装饰后的函数

    Example:
        @execute_async
        def background_task(data):
            # 这个函数会在线程池中异步执行
            return process(data)
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        return submit_task(func, *args, **kwargs)
    return wrapper
