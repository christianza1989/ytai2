"""
Celery Beat Configuration for AI Music Empire V2 Automation

This configuration defines the scheduled tasks for autonomous content generation
and publishing system.
"""

from celery.schedules import crontab

# Celery Beat schedule configuration
beat_schedule = {
    'run-automation-dispatcher-every-15-minutes': {
        'task': 'tasks.automation.dispatch_automation_tasks',
        'schedule': crontab(minute='*/15'),  # Runs every 15 minutes
    },
    'scan-for-trends-every-5-minutes': {
        'task': 'tasks.hijacker.scan_for_trends_task',
        'schedule': crontab(minute='*/5'),  # Runs every 5 minutes for rapid testing
    },
    'cleanup-expired-trends-daily': {
        'task': 'tasks.hijacker.cleanup_expired_trends_task',
        'schedule': crontab(hour=2, minute=0),  # Runs daily at 2:00 AM
    },
}

# Timezone for scheduled tasks
timezone = 'Europe/Vilnius'

# Celery Beat settings
beat_max_loop_interval = 300  # 5 minutes
beat_sync_every = 1

# Result backend settings
result_expires = 3600  # 1 hour
result_cache_max = 10000

# Task routing (optional, for future scaling)
task_routes = {
    'tasks.automation.dispatch_automation_tasks': {'queue': 'automation'},
    'tasks.generation.generate_assets_task': {'queue': 'generation'},
    'tasks.youtube.upload_to_youtube_task': {'queue': 'upload'},
    # V3 Trending Hijacker tasks
    'tasks.hijacker.scan_for_trends_task': {'queue': 'hijacker'},
    'tasks.hijacker.initiate_hijack_task': {'queue': 'hijacker'},
    'tasks.hijacker.finalize_hijack_task': {'queue': 'hijacker'},
    'tasks.hijacker.cleanup_expired_trends_task': {'queue': 'maintenance'},
    'tasks.hijacker.analyze_trend_performance_task': {'queue': 'analytics'},
}

# Task annotations for monitoring
task_annotations = {
    '*': {
        'rate_limit': '100/m',  # Global rate limit
    }
}
