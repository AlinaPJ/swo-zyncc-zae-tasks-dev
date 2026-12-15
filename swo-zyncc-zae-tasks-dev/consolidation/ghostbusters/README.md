# Ghostbusting

These consolidations exist to resolve ghosts created during transformations.

During transformations a 'ghost' object is sometimes created.

To keep transformations flexible we do not want dependencies amongst them.
When data from a source is loaded, infrastructure object(s) are created from it.
Some transformations imply or expect another object to exist, to which the created
object should be linked. Usually this related object is created by another transformation,
To mark this, they create a ghost, an instance of the object they should be linked to,
but without any values. During this consolidation step those ghosts will be merged
with the actual objects they should refer to.

For example from `oracle_db.VDatabase` an `infrastructure.Database` and a related ghost
`infrastructure.DbInstance` are created. The ghost `DbInstance` should be merged with
the `DbInstance` created from `oracle_db.VInstance`.
