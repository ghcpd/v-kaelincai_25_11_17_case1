import json
import os

def load_json(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None

pre = load_json('Project_A_BaselineNotification/results/load_results.json')
post = load_json('Project_B_RefactoredNotification/results/load_results.json')
post_metrics = load_json('Project_B_RefactoredNotification/results/results_post.json')

report = {'baseline': pre or {}, 'refactored': post or {}, 'refactored_metrics': post_metrics or {}}

with open('shared/compare_report.md', 'w') as f:
    f.write('# Automated Compare Report\n\n')
    f.write('## Baseline (Project A) Load Test\n')
    f.write(json.dumps(pre or {}, indent=2))
    f.write('\n\n')
    f.write('## Refactored (Project B) Load Test\n')
    f.write(json.dumps(post or {}, indent=2))
    f.write('\n\n')
    f.write('## Refactored Internal Metrics (DLQ and processing)\n')
    f.write(json.dumps(post_metrics or {}, indent=2))
    f.write('\n')

print('Shared compare_report.md updated')
