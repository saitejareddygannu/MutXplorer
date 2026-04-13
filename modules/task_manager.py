"""
Background Task Manager for Async VCF Processing
Handles long-running analysis tasks with progress tracking
"""

import uuid
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)

class TaskStatus(str, Enum):
    """Task status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETE = "complete"
    FAILED = "failed"

class TaskManager:
    """
    Manages background analysis tasks with progress tracking.
    Stores task state in memory (in production, use Redis/database).
    """
    
    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
        logger.info("TaskManager initialized")
    
    def create_task(self, task_type: str, metadata: Optional[Dict] = None) -> str:
        """
        Create a new task and return task ID.
        
        Args:
            task_type: Type of task (e.g., 'vcf_analysis')
            metadata: Optional task metadata
            
        Returns:
            Task ID (UUID)
        """
        task_id = str(uuid.uuid4())
        
        self.tasks[task_id] = {
            'id': task_id,
            'type': task_type,
            'status': TaskStatus.PENDING,
            'progress': 0,
            'total': 0,
            'message': 'Task created',
            'result': None,
            'error': None,
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'metadata': metadata or {}
        }
        
        logger.info(f"Created task {task_id} (type: {task_type})")
        return task_id
    
    def update_progress(
        self, 
        task_id: str, 
        progress: int, 
        total: int, 
        message: Optional[str] = None
    ) -> None:
        """
        Update task progress.
        
        Args:
            task_id: Task ID
            progress: Current progress count
            total: Total items to process
            message: Optional status message
        """
        if task_id not in self.tasks:
            logger.warning(f"Task {task_id} not found")
            return
        
        self.tasks[task_id]['progress'] = progress
        self.tasks[task_id]['total'] = total
        self.tasks[task_id]['status'] = TaskStatus.PROCESSING
        self.tasks[task_id]['updated_at'] = datetime.utcnow().isoformat()
        
        if message:
            self.tasks[task_id]['message'] = message
        
        percent = int((progress / total * 100)) if total > 0 else 0
        logger.debug(f"Task {task_id}: {progress}/{total} ({percent}%)")
    
    def complete_task(self, task_id: str, result: Any) -> None:
        """
        Mark task as complete with result.
        
        Args:
            task_id: Task ID
            result: Task result data
        """
        if task_id not in self.tasks:
            logger.warning(f"Task {task_id} not found")
            return
        
        self.tasks[task_id]['status'] = TaskStatus.COMPLETE
        self.tasks[task_id]['progress'] = self.tasks[task_id]['total']
        self.tasks[task_id]['result'] = result
        self.tasks[task_id]['message'] = 'Analysis complete'
        self.tasks[task_id]['updated_at'] = datetime.utcnow().isoformat()
        
        logger.info(f"Task {task_id} completed successfully")
    
    def fail_task(self, task_id: str, error: str) -> None:
        """
        Mark task as failed with error.
        
        Args:
            task_id: Task ID
            error: Error message
        """
        if task_id not in self.tasks:
            logger.warning(f"Task {task_id} not found")
            return
        
        self.tasks[task_id]['status'] = TaskStatus.FAILED
        self.tasks[task_id]['error'] = error
        self.tasks[task_id]['message'] = f'Error: {error}'
        self.tasks[task_id]['updated_at'] = datetime.utcnow().isoformat()
        
        logger.error(f"Task {task_id} failed: {error}")
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get task status and result.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task dictionary or None if not found
        """
        return self.tasks.get(task_id)
    
    def cleanup_old_tasks(self, max_age_hours: int = 24) -> int:
        """
        Remove tasks older than max_age_hours.
        
        Args:
            max_age_hours: Maximum age in hours
            
        Returns:
            Number of tasks removed
        """
        from datetime import timedelta
        
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
        removed = 0
        
        for task_id, task in list(self.tasks.items()):
            created = datetime.fromisoformat(task['created_at'])
            if created < cutoff:
                del self.tasks[task_id]
                removed += 1
        
        if removed > 0:
            logger.info(f"Cleaned up {removed} old tasks")
        
        return removed


# Singleton instance
_task_manager = None

def get_task_manager() -> TaskManager:
    """Get singleton task manager instance"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager
