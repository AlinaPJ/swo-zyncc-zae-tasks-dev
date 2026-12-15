# Augmentation

## What does this do

In the Augmentation stage, items in the database may be updated either manually
or automatically. Manual alterations happen via the 'Tools' augmentation interface.
Automatic augmentations happen for items like Cpu and PhysicalMachine objects
based off of known manufacturer specifications of its attributes when known.

## File structure

Most work here happens in the reports directory. The reports generated after
manual augmentation are reports also generated at earlier stages. In the report
tasks here, the report generation functions from the earlier reports are
imported and used. So the reports are the same, but with augmented data and a
different filename prefix.
