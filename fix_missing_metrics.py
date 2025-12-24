"""
Quick script to add missing metrics to resources that don't have them.
Run this once to fix the resources created before the script was fixed.
"""

from database import fetch_all
from collect_data import simulate_usage_metrics

# Find resources without metrics
resources_without_metrics = fetch_all("""
    SELECT r.resource_id, r.name, r.status
    FROM Resources r
    LEFT JOIN UsageMetrics um ON r.resource_id = um.resource_id
    WHERE um.metric_id IS NULL
""")

print(f"Found {len(resources_without_metrics)} resources without metrics\n")

for resource in resources_without_metrics:
    simulate_usage_metrics(resource['resource_id'])

print(f"\n✅ Added metrics to {len(resources_without_metrics)} resources")
