"""Expose only allowlisted, aggregate gauges inside the monitoring network."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path

TASKS=('quality','iceberg','dbt_star','lineage','publish')


def metrics(state):
    q=state.get('quality',{})
    output=[]
    def emit(name,value,labels=''):
        if value is not None:
            output.append(f'energy_{name}{labels} {float(value)}')
    emit('run_success',int(state['status']=='success'))
    emit('run_failed',int(state['status']=='failed'))
    emit('last_success_timestamp_seconds',state.get('last_success'))
    emit('elapsed_seconds',state.get('elapsed'))
    emit('batch_peak_bytes',state.get('peak_bytes'))
    emit('rows_valid',q.get('accepted'))
    emit('rows_rejected',q.get('quarantined'))
    emit('dbt_tests_passed',state.get('dbt'))
    if state['status']=='success' and state.get('elapsed'):
        emit('batch_rows_per_second',q['accepted']/state['elapsed'])
    for name in TASKS:
        item=state['tasks'].get(name,{})
        labels='{task="'+name+'"}'
        emit('task_seconds',item.get('seconds'),labels)
        emit('task_success',int(item.get('status')=='success'),labels)
    return ('\n'.join(output)+'\n').encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/metrics':
            return self.send_error(404)
        try:
            content=metrics(json.loads(Path('/state/state.json').read_text()))
        except (KeyError,OSError,TypeError,ValueError):
            return self.send_error(503)
        self.send_response(200)
        self.send_header('Content-Type','text/plain; version=0.0.4')
        self.end_headers()
        self.wfile.write(content)


if __name__=='__main__':
    HTTPServer(('0.0.0.0',9191),Handler).serve_forever()
