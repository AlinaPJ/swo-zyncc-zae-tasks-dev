# ZAE data models — overview

Brief map of the `zae-data-models` package (imported as `zae_data_models`) for orientation. It is
not the source of truth and lists no individual fields:

- Models, fields and `__relations__`: the installed `zae_data_models` source (version pinned in
  zae-taskrunner `deps/private/requirements-private.txt`).
- Allowed connections between models: `model_graph` from `taskrunner.graphdb`.
- Database usage: zae-taskrunner `taskrunner/database/README.md`.

The detailed per-model reference that used to live here belongs in the zae-data-models repository.

## Base classes (`zae_data_models.base_models`)

| Class | Meaning | Stored by |
| --- | --- | --- |
| `Record` | Any document (vertex) | — |
| `Relation` | Any directed edge | — |
| `RawDataRecord` | Data as extracted from an evidence file | raw_data_loading |
| `ProvenRecord` | Normalized record proven by raw data | transformations |
| `ConsolidatedMixin` | Merged copy of one or more proven records (`Consolidated<Name>`) | consolidation |

A model declares its outgoing edges in `__relations__` as `(RelationClass, TargetModel or table
name)` tuples, with cardinality comments (`# M-1`, `# 1-M`, `# M-M`, `# 1-1`); `_relations()` returns
them. Collection names are `<module>_<snake_case_name>` (e.g. `infrastructure_abstract_machine`).

## Modules

| Module | Holds |
| --- | --- |
| `files` | `EvidenceSet`, `EvidenceFile` (discovery) |
| `fnms`, `ebs`, `sap`, `microsoft`, `oracle_db`, `rv_tools`, `vmw_pcli`, `sccm`, `snow`, `lansweeper`, `hp_ud`, `unix`, `windows`, `weblogic`, `hyperion`, `peoplesoft`, `azure_exports`, `transactions`, `workshop`, `softwareone_script`, `generic`, `provided`, `xml_files` | Raw source models, one module per source (`xml_files.XpathMatched` holds XPath results) |
| `infrastructure` | Normalized infrastructure (`AbstractMachine`, `SoftwareComponent`, `Database`, `DbInstance`, configurations, …) and their consolidated variants |
| `tangible` | `PhysicalMachine`, `Cpu`, `NumaNode`, `Individual` and consolidated variants |
| `products` | `SoftwareProduct` (identification) |
| `tag` | `Tag` and `ConsolidatedTag` |
| `entitlements` | `Entitlement`, `PriceList` and consolidated variants |
| `licensing` | `LicensableUnit`, `RequiredLicense`, metric messages, … |
| `hardware_models` | `CpuModel`, `PhysicalMachineModel` reference data |
| `state` | `State` |
| `relations` | All edge classes (below) |

The package also exports per-stage model lists (`discovery_model_list`, `raw_data_loading_model_list`,
`transformations_model_list`, …) that stage `clear.py` tasks use.

## Relation types

| Relation Class | Table Name | Semantic Meaning |
|---|---|---|
| Accesses | `relation_accesses` | User/entity accesses a resource/system |
| AppliesTo | `relation_applies_to` | License/rule/sku applies to an entity |
| BacksUp | `relation_backs_up` | Database backs up another database |
| BelongsTo | `relation_belongs_to` | Entity belongs to a parent entity |
| Consolidates | `relation_consolidates` | Consolidated model (FROM) → infrastructure/proven model (TO). Records which proven records were merged into a consolidated record. Use this edge to trace why a consolidated field has an unexpected or conflicting value. |
| Contains | `relation_contains` | Parent contains child entities |
| Covers | `relation_covers` | Entitlement covers a licensable unit |
| Creates | `relation_creates` | User creates sessions/usage events |
| Excludes | `relation_excludes` | License excludes certain entities |
| FoundIn | `relation_found_in` | Record found in an evidence file |
| Has | `relation_has` | Entity has/owns a component. Shared collection used by many FROM/TO model pairs. Key DB pair: `SoftwareComponent` (FROM) → `DbInstance` (TO) — the grouping key used during consolidation of database SoftwareComponents. |
| Identifies | `relation_identifies` | Tag identifies a product |
| Includes | `relation_includes` | Entity includes sub-entities |
| IsA | `relation_is_a` | Inheritance/type relationship |
| IsAllocatedTo | `relation_is_allocated_to` | Resource allocated to an entity |
| IsAuthorizedFor | `relation_is_authorized_for` | User authorized for transaction/action |
| IsAuthorizedToUse | `relation_is_authorized_to_use` | User authorized to use system/responsibility |
| IsConnected | `relation_is_connected` | Network/physical connection |
| IsDefinedIn | `relation_is_defined_in` | Role/entity defined in a system |
| IsOn | `relation_is_on` | Software installed on hardware |
| IsPartOf | `relation_is_part_of` | Component is part of a larger entity |
| IsRunning | `relation_is_running` | Process/engine is running |
| JoinedWith | `relation_joined_with` | Records joined for analysis |
| Manages | `relation_manages` | Software manages infrastructure |
| PointsTo | `relation_points_to` | Configuration points to a resource |
| Proves | `relation_proves` | Raw data model (FROM) → infrastructure/proven model (TO). Records which raw record produced which infrastructure record. Use this edge to trace a consolidated object back to its source evidence. |
| Quantifies | `relation_quantifies` | License quantifies usage |
| RefersTo | `relation_refers_to` | Configuration refers to an entity |
| Summarizes | `relation_summarizes` | Summary record aggregates details |
| Uses | `relation_uses` | Software uses another component/feature |

## Tracing data

1. Raw record → `FoundIn` → `EvidenceFile`
2. Raw record → `Proves` → proven (infrastructure / tangible) record
3. Consolidated record → `Consolidates` → proven record
4. `SoftwareProduct` → `Identifies` → consolidated component, database, …
5. `RequiredLicense` → `Quantifies` → `LicensableUnit`

## Key relationship patterns

### Hardware Stack
```
PhysicalMachine
    ├─ Has ─→ Cpu ─→ BelongsTo ─→ NumaNode
    │
    └─ IsOn (reverse) ─→ AbstractMachine
                              ├─ RefersTo (reverse) ─→ CloudConfiguration
                              ├─ RefersTo (reverse) ─→ VirtualConfiguration
                              ├─ RefersTo (reverse) ─→ LparConfiguration
                              ├─ RefersTo (reverse) ─→ LdomConfiguration
                              ├─ RefersTo (reverse) ─→ ZoneConfiguration
                              └─ IsOn (reverse) ─→ SoftwareComponent
```

### Software Stack
```
SoftwareComponent
    ├─ IsOn ─→ AbstractMachine
    ├─ Has ─→ DbInstance
    ├─ Has ─→ VirtualConfiguration
    ├─ Has ─→ WblDomain / WblInstance
    ├─ Manages ─→ DbInstance, VirtualConfiguration, Partitions
    └─ Uses ─→ Database, DbFeature, SoftwareComponent
```

### Database Hierarchy
```
Database (CDB)
    ├─ BacksUp ─→ Database (Standby)
    ├─ Contains ─→ Database (PDB)
    ├─ IsConnected ─→ DbInstance
    └─ BelongsTo (reverse) ─→ DbFeature
```

### EBS User Access
```
EbsUser
    ├─ Has ─→ EbsAuthorization ─→ IsAuthorizedToUse ─→ EbsResponsibility
    │                                                        │
    └─ Creates ─→ EbsLogin ─→ Accesses ─→ ─────────────────┘
                                                             │
                                                             └─ IsPartOf ─→ EbsApplication
```

### SAP User Access
```
SapUser
    ├─ IsAuthorizedToUse ─→ SapInstance ─→ Creates ─→ SapUsage
    ├─ Has ─→ SapAuthorization ─→ IsAuthorizedToUse ─→ SapRole
    │                                                      │
    └─ IsPartOf ─→ SapGroup                                ├─ IsDefinedIn ─→ SapInstance
                                                           └─ IsAuthorizedFor ─→ SapTransaction
```

### SAP System Hierarchy
```
SapSoftwareProduct
    └─ Has ─→ SapInstallation
                 └─ Contains ─→ SapSystem
                                    ├─ Has ─→ SapInstance
                                    ├─ Has ─→ SapComponent ─→ Contains ─→ SapEngine
                                    └─ Uses ─→ SoftwareComponent
```

### Microsoft 365 Usage
```
EntraIdAccount
    ├─ Creates ─→ Usage ─→ Accesses ─→ Feature
    │                              ├─→ SoftwareComponent
    │                              ├─→ OnlineComponent
    │                              ├─→ MobileComponent
    │                              └─→ WebComponent
    │
    └─ IsAllocatedTo (reverse) ─→ MicrosoftAssignedProduct
```

### Licensing Flow
```
SoftwareProduct
    ├─ Identifies ─→ SoftwareComponent, Database, etc.
    │
    └─ AppliesTo (reverse) ─→ RequiredLicense
                                    ├─ Quantifies ─→ LicensableUnit
                                    │                    │
                                    │                    └─ Uses ─→ Infrastructure entities
                                    │
                                    └─ Summarizes (reverse) ─→ Consumption

EntitlementSummary
    ├─ Covers ─→ LicensableUnit
    └─ AppliesTo ─→ SoftwareProduct
```
