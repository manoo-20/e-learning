import os
from flask import jsonify

def check_scalability():
    """Diagnostic script to check scalability"""
    results = {
        'docker': False,
        'database': 'Unknown',
        'async_worker': False,
        'cache': False
    }
    
    # Check Docker
    if os.path.exists('Dockerfile') and os.path.exists('docker-compose.yml'):
        results['docker'] = True
        
    # Check Async Workers
    if os.path.exists('make_celery.py') and os.path.exists('tasks.py'):
        results['async_worker'] = True
    
    # Check Database Config (Simple string check)
    with open('config.py', 'r') as f:
        config_content = f.read()
        if 'postgresql' in config_content or 'DATABASE_URL' in config_content:
            results['database'] = 'PostgreSQL Ready'
        else:
            results['database'] = 'SQLite Only'
            
    # Check Cache Config
    if 'REDIS_URL' in config_content:
        results['cache'] = True
        
    return results

if __name__ == "__main__":
    print(check_scalability())
