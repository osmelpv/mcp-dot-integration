# MCP Dot Integration

Development repository for the integration between Codex and Gentle Shell. The Python distribution is named `mcp-dot-feedback`. This project is in preview. No stable 1.0 release is available.

## Pruebas en español

[Guía de instalación y primera prueba](docs/pruebas.md) · [Reportar un problema con capturas](https://github.com/osmelpv/mcp-dot-integration/issues/new?template=fallo.yml)

Puedes reportar fallos con tu cuenta de GitHub. El equipo se encarga del versionado. Los reportes son públicos.

## Release process

- Test in an isolated Linux or WSL installation with a dedicated profile, queue, and project.
- Review the source, distribution rights, archive inventory, and test results before publishing a package.
- Publish a versioned archive and its SHA-256 checksum before promoting the matching catalog under `channels/preview/`. Use a separate `channels/stable/` catalog only after acceptance.
- Codex must ask before updating. A busy installation keeps its current version. Verify the new version, delivery to the intended conversation, and rollback before promoting a build.

Do not commit local profiles, transcripts, credentials, queues, memory stores or machine-specific monitoring data.
