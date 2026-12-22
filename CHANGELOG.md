# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.4] - 2026-12-22

- Synchronize rust/Cargo.toml version (1.0.2 -> 1.0.4) with pyproject.toml and taxis.__version__, verify Rust/Python gates, and prepare sterile RC.

## [1.0.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.0.1] - 2026-12-08

### Added
- Added `docs/spec.md`, `examples/01_quickstart.py`, and `CHANGELOG.md`.
- Added version badge, `## Technical Architecture & Specialist Reference`, and `## Maintainer` sections to `README.md`.

### Changed
- Bumped version to `1.0.1` across `pyproject.toml`, `src/taxis/__init__.py`, `rust/Cargo.toml`, and `README.md`.
- Updated `pyproject.toml` description to state concrete orchestration pains solved.
