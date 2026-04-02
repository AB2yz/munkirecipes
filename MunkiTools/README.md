# MunkiTools AutoPkg recipes

This folder contains AutoPkg recipes for importing the latest MunkiTools release from GitHub into Munki.

## Included recipes

Base recipes:
- `MunkiTools.download.recipe`
- `MunkiTools.munki.recipe`

Override recipes:
- `MunkiTools.munki.recipe.override`

## Source

Latest release API:
- `https://api.github.com/repos/munki/munki/releases/latest`

Expected package asset pattern:
- `https://github.com/munki/munki/releases/download/<tag>/munkitools-<version>.pkg`

## What it does

- queries the latest Munki GitHub release
- extracts the current `munkitools-*.pkg` download URL
- downloads the package
- imports it into Munki

## Example usage

```bash
autopkg run -v MunkiTools.munki.recipe MUNKI_REPO=/Users/Shared/munki_repo
```

Or with override:

```bash
autopkg run -v MunkiTools.munki.recipe.override MUNKI_REPO=/Users/Shared/munki_repo
```

## Notes

- The recipe tracks whatever package GitHub marks as the latest Munki release.
- If Munki changes the asset naming convention away from `munkitools-*.pkg`, update the regex in `MunkiTools.download.recipe`.
