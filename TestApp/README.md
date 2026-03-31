# TestApp AutoPkg recipes

This folder contains AutoPkg recipes for importing TestApp into Munki.

## Included recipes

Base recipes:
- `TestApp.download.recipe`
- `TestApp-arm64.munki.recipe`
- `TestApp-x64.munki.recipe`

Override recipes:
- `TestApp-arm64.munki.recipe.override`
- `TestApp-x64.munki.recipe.override`

## Package URLs
- Apple Silicon: `https://example.com/testapp-arm64.pkg`
- Intel: `https://example.com/testapp-x64.pkg`

## Defaults

- catalog: `Curious`
- category: `Utility`
- developer: `Test Vendor`
- repo subdirectory: `apps/TestApp`
- item name: `TestApp`
- icon: `TestApp.png`
- minimum macOS version: `11.0`
- uninstall method: `removepackages`
- unattended install: `true`
- unattended uninstall: `false`

## Example usage

```bash
autopkg run -v TestApp-arm64.munki.recipe.override MUNKI_REPO=/Users/Shared/munki_repo
```

```bash
autopkg run -v TestApp-x64.munki.recipe.override MUNKI_REPO=/Users/Shared/munki_repo
```

## Notes

- These recipes are generated for flat package URLs.
- Review package metadata and pkginfo values before production use.
- Architecture-specific recipes use Munki `arch` filtering when more than one architecture is defined.
