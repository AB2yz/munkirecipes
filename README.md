# Suite AutoPkg recipes

This repository contains AutoPkg recipes for importing both Apple Silicon and Intel builds of Suite into Munki.

## Included recipes

Base recipes:
- `Suite.download.recipe`
- `Suite-arm64.munki.recipe`
- `Suite-x64.munki.recipe`

Override recipes:
- `Suite-arm64.munki.recipe.override`
- `Suite-x64.munki.recipe.override`

## What they do

- Download the installer package from the vendor-hosted URL pattern:
  - `https://saturn-installer-prd-124359286071-bucket.s3-accelerate.amazonaws.com/suite-installer-osx-%ARCHITECTURE%.pkg`
- Extract the version from the flat package `Distribution` metadata
- Import the package into Munki under:
  - `apps/Suite`
- Create architecture-specific pkginfo while keeping the Munki item name as `Suite`
- Use the `arch` key so the correct item targets the correct Mac architecture

## Current observed package metadata

### Apple Silicon
- filename pattern: `suite-installer-osx-arm64-%version%.pkg`
- app name: `Suite.app`
- bundle identifier: `io.suite.suitefs`
- version: `65.36.0`
- architecture: `arm64`
- minimum macOS version: `11.0`

### Intel
- filename pattern: `suite-installer-osx-x64-%version%.pkg`
- app name: `Suite.app`
- bundle identifier: `io.suite.suitefs`
- version: `65.36.0`
- architecture: `x86_64`
- minimum macOS version: `11.0`

## Example usage

Directly:

```bash
autopkg run -v Suite-arm64.munki.recipe MUNKI_REPO=/Users/Shared/munki_repo
autopkg run -v Suite-x64.munki.recipe MUNKI_REPO=/Users/Shared/munki_repo
```

Using overrides in AutoPkgr / AutoPkg:

```bash
autopkg run -v Suite-arm64.munki.recipe.override MUNKI_REPO=/Users/Shared/munki_repo
autopkg run -v Suite-x64.munki.recipe.override MUNKI_REPO=/Users/Shared/munki_repo
```

## Recipe generator

A reusable generator script is included at:

- `scripts/new_flat_pkg_recipe.py`

Run it from the repo root and follow the prompts:

```bash
python3 scripts/new_flat_pkg_recipe.py
```

It will:

- create a new recipe folder for an app
- generate flat-pkg download, munki, and override recipes
- validate the plists
- stage the files in git
- create a commit automatically if you confirm
- ask before pushing to GitHub

## Notes

Defaults currently aligned to your existing pkginfo style:

- catalog: `Curious`
- category: `File Server`
- repo subdirectory: `apps/Suite`
- item name: `Suite`
- shared icon: `Suite.png`
- uninstall method: `removepackages`
- unattended install: `true`
- unattended uninstall: `false`

## Why the item name is shared

Both architecture recipes use the same Munki item name (`Suite`) and set an architecture filter:

- Apple Silicon recipe uses `arch = arm64`
- Intel recipe uses `arch = x86_64`

That allows Munki to offer the correct build for the target Mac without changing your Munki repo naming structure.
