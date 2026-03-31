#!/usr/bin/env python3
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from string import Template

DEFAULTS = {
    "catalog": "Curious",
    "category": "Productivity",
    "developer": "",
    "icon_name": "",
    "munki_repo_subdir_prefix": "apps",
    "github_repo": "AB2yz/munkirecipes",
}

DOWNLOAD_RECIPE_TEMPLATE = Template("""<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<!DOCTYPE plist PUBLIC \"-//Apple Computer//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">
<plist version=\"1.0\">
<dict>
    <key>Description</key>
    <string>Downloads the $app_display installer package and extracts version information from the flat package metadata.</string>
    <key>Identifier</key>
    <string>com.github.$github_owner.download.$app_token</string>
    <key>Input</key>
    <dict>
        <key>NAME</key>
        <string>$common_name</string>
        <key>ARCHITECTURE</key>
        <string>$default_architecture</string>
        <key>URL</key>
        <string>$url_pattern</string>
    </dict>
    <key>MinimumVersion</key>
    <string>2.3</string>
    <key>ParentRecipe</key>
    <string>com.github.autopkg.download</string>
    <key>Process</key>
    <array>
        <dict>
            <key>Processor</key>
            <string>URLDownloader</string>
            <key>Arguments</key>
            <dict>
                <key>url</key>
                <string>%URL%</string>
            </dict>
        </dict>
        <dict>
            <key>Processor</key>
            <string>FlatPkgUnpacker</string>
            <key>Arguments</key>
            <dict>
                <key>flat_pkg_path</key>
                <string>%pathname%</string>
                <key>destination_path</key>
                <string>%RECIPE_CACHE_DIR%/unpacked</string>
            </dict>
        </dict>
        <dict>
            <key>Processor</key>
            <string>Versioner</string>
            <key>Arguments</key>
            <dict>
                <key>input_plist_path</key>
                <string>%RECIPE_CACHE_DIR%/unpacked/Distribution</string>
                <key>plist_version_key</key>
                <string>product.version</string>
            </dict>
        </dict>
        <dict>
            <key>Processor</key>
            <string>EndOfCheckPhase</string>
        </dict>
    </array>
</dict>
</plist>
""")

MUNKI_RECIPE_TEMPLATE = Template("""<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<!DOCTYPE plist PUBLIC \"-//Apple Computer//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">
<plist version=\"1.0\">
<dict>
    <key>Description</key>
    <string>Downloads the $arch_label $app_display installer package and imports it into Munki.</string>
    <key>Identifier</key>
    <string>com.github.$github_owner.munki.$app_token-$recipe_arch</string>
    <key>Input</key>
    <dict>
        <key>ARCHITECTURE</key>
        <string>$url_arch</string>
        <key>MUNKI_REPO_SUBDIR</key>
        <string>$munki_repo_subdir</string>
        <key>NAME</key>
        <string>$common_name</string>
        <key>PKG_FILENAME</key>
        <string>$pkg_filename</string>
        <key>pkginfo</key>
        <dict>
            <key>arch</key>
            <string>$munki_arch</string>
            <key>catalogs</key>
            <array>
                <string>$catalog</string>
            </array>
            <key>category</key>
            <string>$category</string>
            <key>description</key>
            <string>$description</string>
            <key>developer</key>
            <string>$developer</string>
            <key>display_name</key>
            <string>$display_name</string>
            <key>icon_name</key>
            <string>$icon_name</string>
            <key>minimum_os_version</key>
            <string>$minimum_os_version</string>
            <key>name</key>
            <string>$common_name</string>
            <key>unattended_install</key>
            <$unattended_install/>
            <key>unattended_uninstall</key>
            <$unattended_uninstall/>
            <key>uninstall_method</key>
            <string>$uninstall_method</string>
            <key>uninstallable</key>
            <$uninstallable/>
        </dict>
    </dict>
    <key>MinimumVersion</key>
    <string>2.3</string>
    <key>ParentRecipe</key>
    <string>com.github.$github_owner.download.$app_token</string>
    <key>Process</key>
    <array>
        <dict>
            <key>Processor</key>
            <string>URLDownloader</string>
            <key>Arguments</key>
            <dict>
                <key>filename</key>
                <string>%PKG_FILENAME%</string>
            </dict>
        </dict>
        <dict>
            <key>Processor</key>
            <string>MunkiImporter</string>
            <key>Arguments</key>
            <dict>
                <key>pkg_path</key>
                <string>%pathname%</string>
                <key>repo_subdirectory</key>
                <string>%MUNKI_REPO_SUBDIR%</string>
            </dict>
        </dict>
    </array>
</dict>
</plist>
""")

OVERRIDE_TEMPLATE = Template("""<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<!DOCTYPE plist PUBLIC \"-//Apple Computer//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">
<plist version=\"1.0\">
<dict>
    <key>Identifier</key>
    <string>com.github.$github_owner.munki.$app_token-$recipe_arch.override</string>
    <key>ParentRecipe</key>
    <string>com.github.$github_owner.munki.$app_token-$recipe_arch</string>
    <key>Input</key>
    <dict>
        <key>MUNKI_REPO_SUBDIR</key>
        <string>$munki_repo_subdir</string>
    </dict>
</dict>
</plist>
""")

README_TEMPLATE = Template("""# $app_display AutoPkg recipes

This folder contains AutoPkg recipes for importing $app_display into Munki.

## Included recipes

Base recipes:
$base_recipe_lines

Override recipes:
$override_recipe_lines

## Package URLs
$url_lines

## Defaults

- catalog: `$catalog`
- category: `$category`
- developer: `$developer`
- repo subdirectory: `$munki_repo_subdir`
- item name: `$common_name`
- icon: `$icon_name`
- minimum macOS version: `$minimum_os_version`
- uninstall method: `$uninstall_method`
- unattended install: `$unattended_install_plain`
- unattended uninstall: `$unattended_uninstall_plain`

## Example usage

$usage_lines

## Notes

- These recipes are generated for flat package URLs.
- Review package metadata and pkginfo values before production use.
- Architecture-specific recipes use Munki `arch` filtering when more than one architecture is defined.
""")


def slugify(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^A-Za-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or "app"


def tokenise(value: str) -> str:
    slug = slugify(value)
    parts = [p.capitalize() for p in slug.split("-") if p]
    return "".join(parts) or "App"


def prompt(label, default=None, required=True):
    if default not in (None, ""):
        raw = input(f"{label} [{default}]: ").strip()
        value = raw if raw else default
    else:
        value = input(f"{label}: ").strip()
    if required and not value:
        print(f"{label} is required.", file=sys.stderr)
        return prompt(label, default=default, required=required)
    return value


def yes_no(label, default=False):
    suffix = "Y/n" if default else "y/N"
    raw = input(f"{label} [{suffix}]: ").strip().lower()
    if not raw:
        return default
    return raw in {"y", "yes"}


def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, check=True)


def validate_plists(folder: Path):
    for path in sorted(folder.glob("*.recipe")) + sorted(folder.glob("*.override")):
        subprocess.run(["plutil", "-lint", str(path)], check=True)


def build_args():
    parser = argparse.ArgumentParser(description="Generate AutoPkg flat-pkg Munki recipes and optionally commit/push them.")
    parser.add_argument("--non-interactive", action="store_true", help="Require values to be passed via flags.")
    parser.add_argument("--app-name")
    parser.add_argument("--vendor")
    parser.add_argument("--catalog")
    parser.add_argument("--category")
    parser.add_argument("--icon-name")
    parser.add_argument("--repo-subdir")
    parser.add_argument("--minimum-os-version")
    parser.add_argument("--arm64-url")
    parser.add_argument("--x64-url")
    parser.add_argument("--display-name")
    parser.add_argument("--description")
    parser.add_argument("--github-repo", default=DEFAULTS["github_repo"])
    parser.add_argument("--recipe-root", default=".")
    parser.add_argument("--commit", action="store_true", default=True)
    return parser.parse_args()


def main():
    args = build_args()
    recipe_root = Path(args.recipe_root).resolve()

    def get_value(flag_value, label, default=None, required=True):
        if flag_value not in (None, ""):
            return flag_value
        if args.non_interactive:
            if required:
                raise SystemExit(f"Missing required argument: {label}")
            return default
        return prompt(label, default=default, required=required)

    app_name = get_value(args.app_name, "App name")
    vendor = get_value(args.vendor, "Developer / vendor", default=DEFAULTS["developer"])
    catalog = get_value(args.catalog, "Catalog", default=DEFAULTS["catalog"])
    category = get_value(args.category, "Category", default=DEFAULTS["category"])
    icon_name = get_value(args.icon_name, "Shared icon name", default=f"{app_name}.png")
    repo_subdir = get_value(args.repo_subdir, "Munki repo subdirectory", default=f"{DEFAULTS['munki_repo_subdir_prefix']}/{app_name}")
    minimum_os_version = get_value(args.minimum_os_version, "Minimum macOS version", default="11.0")
    arm64_url = get_value(args.arm64_url, "Apple Silicon flat pkg URL", required=False)
    x64_url = get_value(args.x64_url, "Intel flat pkg URL", required=False)
    display_name = get_value(args.display_name, "Munki display name", default=app_name)
    description = get_value(args.description, "Description", default=f"{app_name} for Mac")

    if not arm64_url and not x64_url:
        raise SystemExit("At least one architecture URL is required.")

    github_owner = args.github_repo.split("/")[0]
    app_token = tokenise(app_name)
    folder_name = app_name.strip()
    folder = recipe_root / folder_name
    folder.mkdir(parents=True, exist_ok=True)

    architectures = []
    if arm64_url:
        architectures.append({
            "recipe_arch": "arm64",
            "url_arch": "arm64",
            "munki_arch": "arm64",
            "arch_label": "Apple Silicon",
            "url": arm64_url,
            "pkg_filename": "suite-installer-osx-arm64-%version%.pkg" if "suite-installer-osx-arm64.pkg" in arm64_url else f"{slugify(app_name)}-arm64-%version%.pkg",
            "description": f"{description} with M-Chip" if "M-Chip" not in description else description,
        })
    if x64_url:
        architectures.append({
            "recipe_arch": "x64",
            "url_arch": "x64",
            "munki_arch": "x86_64",
            "arch_label": "Intel",
            "url": x64_url,
            "pkg_filename": "suite-installer-osx-x64-%version%.pkg" if "suite-installer-osx-x64.pkg" in x64_url else f"{slugify(app_name)}-x64-%version%.pkg",
            "description": f"{description} with Intel Chip" if "Intel" not in description else description,
        })

    default_architecture = architectures[0]["url_arch"]
    url_pattern = arm64_url or x64_url
    if arm64_url and x64_url:
        url_pattern = re.sub(r"arm64|x64", "%ARCHITECTURE%", arm64_url)

    common_name = display_name
    unattended_install = "true"
    unattended_uninstall = "false"
    uninstallable = "true"
    uninstall_method = "removepackages"

    download_recipe = DOWNLOAD_RECIPE_TEMPLATE.substitute(
        app_display=app_name,
        github_owner=github_owner,
        app_token=app_token,
        common_name=common_name,
        default_architecture=default_architecture,
        url_pattern=url_pattern,
    )
    write_file(folder / f"{app_name}.download.recipe", download_recipe)

    base_recipe_lines = [f"- `{app_name}.download.recipe`"]
    override_recipe_lines = []
    usage_lines = []
    url_lines = []

    for arch in architectures:
        base_name = f"{app_name}-{arch['recipe_arch']}.munki.recipe"
        override_name = f"{app_name}-{arch['recipe_arch']}.munki.recipe.override"
        recipe = MUNKI_RECIPE_TEMPLATE.substitute(
            app_display=app_name,
            github_owner=github_owner,
            app_token=app_token,
            recipe_arch=arch["recipe_arch"],
            url_arch=arch["url_arch"],
            munki_repo_subdir=repo_subdir,
            common_name=common_name,
            pkg_filename=arch["pkg_filename"],
            munki_arch=arch["munki_arch"],
            catalog=catalog,
            category=category,
            description=arch["description"],
            developer=vendor,
            display_name=display_name,
            icon_name=icon_name,
            minimum_os_version=minimum_os_version,
            unattended_install=unattended_install,
            unattended_uninstall=unattended_uninstall,
            uninstall_method=uninstall_method,
            uninstallable=uninstallable,
            arch_label=arch["arch_label"],
        )
        write_file(folder / base_name, recipe)

        override = OVERRIDE_TEMPLATE.substitute(
            github_owner=github_owner,
            app_token=app_token,
            recipe_arch=arch["recipe_arch"],
            munki_repo_subdir=repo_subdir,
        )
        write_file(folder / override_name, override)

        base_recipe_lines.append(f"- `{base_name}`")
        override_recipe_lines.append(f"- `{override_name}`")
        usage_lines.append(f"```bash\nautopkg run -v {override_name} MUNKI_REPO=/Users/Shared/munki_repo\n```")
        url_lines.append(f"- {arch['arch_label']}: `{arch['url']}`")

    readme = README_TEMPLATE.substitute(
        app_display=app_name,
        base_recipe_lines="\n".join(base_recipe_lines),
        override_recipe_lines="\n".join(override_recipe_lines) or "- None",
        url_lines="\n".join(url_lines),
        catalog=catalog,
        category=category,
        developer=vendor,
        munki_repo_subdir=repo_subdir,
        common_name=common_name,
        icon_name=icon_name,
        minimum_os_version=minimum_os_version,
        uninstall_method=uninstall_method,
        unattended_install_plain=unattended_install,
        unattended_uninstall_plain=unattended_uninstall,
        usage_lines="\n\n".join(usage_lines),
    )
    write_file(folder / "README.md", readme)

    validate_plists(folder)

    print(f"\nCreated recipe set in: {folder}\n")
    for p in sorted(folder.iterdir()):
        print(f"- {p.name}")

    run(["git", "add", str(folder)], cwd=recipe_root)
    if yes_no("Create a git commit now?", default=True):
        commit_message = f"Add {app_name} AutoPkg flat pkg recipes"
        run(["git", "commit", "-m", commit_message], cwd=recipe_root)
        print(f"Committed: {commit_message}")
    else:
        print("Skipped commit.")

    if yes_no("Push to GitHub now?", default=False):
        run(["git", "push", "origin", "main"], cwd=recipe_root)
        print(f"Pushed to https://github.com/{args.github_repo}")
    else:
        print("Not pushed. Review and push when ready.")


if __name__ == "__main__":
    main()
