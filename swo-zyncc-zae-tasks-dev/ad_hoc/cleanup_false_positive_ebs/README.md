# Cleanup False Positive EBS

Remove false positive E-Business Suite (EBS) detections from consolidated data.

## Problem

During transformations, EBS users in `dba_users.csv` trigger creation of EBS software components and `Uses` relations. However, some databases have EBS-related users but don't actually run E-Business Suite (confirmed by absence of GREPEBS data in `oraproducts.csv`).

## Solution

Let transformations create potential false positives quickly, then run this ad_hoc script after consolidation to:
1. Group all EBS components by database (evidence set)
2. Check once per database if GREPEBS exists
3. Delete false positive components with their relations

## Logic

- **oraproducts.csv doesn't exist** → Cannot validate → Keep EBS (user decision)
- **oraproducts.csv exists WITH DbaObjects** → GREPEBS found → Keep EBS (valid)
- **oraproducts.csv exists WITHOUT DbaObjects** → No GREPEBS → **Delete EBS** (false positive)

The GREPEBS section in oraproducts.csv not being empty is definitive proof of E-Business Suite running.

## Usage

### Dry Run (Safe - No Changes)

```python
from ad_hoc.cleanup_false_positive_ebs import cleanup_false_positive_ebs

# This will only report what would be deleted
result = cleanup_false_positive_ebs.delete_false_positive_ebs_components(dry_run=True)

print(f'Valid EBS: {len(result["valid_ebs"])}')
print(f'Cannot validate: {len(result["cannot_validate"])}')
print(f'Would delete: {len(result["false_positives"])}')
```

### Live Run (Actually Deletes)

```python
result = cleanup_false_positive_ebs.delete_false_positive_ebs_components(dry_run=False)
```

### Command Line

```bash
cd zae-tasks
python3 -c "from ad_hoc.cleanup_false_positive_ebs import cleanup_false_positive_ebs; cleanup_false_positive_ebs.delete_false_positive_ebs_components(dry_run=True)"
```

## Returns

Dictionary with three keys:
- `valid_ebs`: List of component IDs to keep (GREPEBS exists)
- `cannot_validate`: List of component IDs to keep (no oraproducts file)
- `false_positives`: List of component IDs deleted (oraproducts exists, no GREPEBS)

## Performance

- Groups by evidence set (database), not by user
- Checks each database's oraproducts.csv once
- Much faster than per-user transformation validation
- Uses `db.bulk_delete()` for efficient deletion with automatic relation cascade

## Notes

- Deletion automatically removes `Uses` relations via cascade
- Safe to run multiple times (idempotent)
- Always run dry_run first to review what would be deleted
- Check logs for detailed per-database validation results
