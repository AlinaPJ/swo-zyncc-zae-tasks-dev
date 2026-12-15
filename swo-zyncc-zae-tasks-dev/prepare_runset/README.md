# Prepare runset

## Archives

Currently these types of archive files which are supported:
- Zip (zip)
- Tar (tar, tar.gz, tar.bz2, tar.lzma, tgz)
- 7-Zip (7z)
- RAR (rar)
- Outlook messages (msg)

Each archive is extracted into a directory with the same name (without the
extension). The extracted files are searched for more archives, which are
extracted in the same manner, and so on.

### Zyncc Workflow and Zyncc Upload metadata

Special handling is implemented to handle data provided via Zyncc Workflow
or Zyncc Upload. These apps provide additional metadata in the archives containing
the data to be analysed. The `data_extraction` task takes this metadata into
account when creating the `metadata.yml` files for the extracted data.
Workflow metadata keeps how each file was received (path, upload date, uploader and
transfer method) in the nearest generated `metadata.yml`, including when the CSV
covers multiple assessments. Existing metadata files are not overwritten, and
already extracted archives are skipped. If the metadata of an archive cannot be
generated, the archive is reported as failed and its directory is removed, so
extraction can be retried after fixing it.

## Data was extracted

If archives were encountered and extracted the ZAE will halt after this
stage to allow manual verification if the extraction went correctly.

## Runset

The extracted files will be part of the Runset.
