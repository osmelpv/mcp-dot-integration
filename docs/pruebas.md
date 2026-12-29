# Probar la integración de Codex con Gentlemann

[**Reportar un problema**](https://github.com/osmelpv/mcp-dot-integration/issues/new?template=fallo.yml) · [Ver problemas abiertos](https://github.com/osmelpv/mcp-dot-integration/issues)

Puedes probar el producto sin permisos de escritura. Para reportar un fallo, inicia sesión en GitHub con tu propia cuenta. El equipo se encarga del versionado y del diagnóstico.

## 1. Preparar la prueba con Codex

La prueba completa requiere Windows con Ubuntu en WSL, Codex, Herdr y Gentle Shell con un proveedor que funcione. El proveedor puede cobrar por el uso. Haz la prueba en una carpeta vacía con datos ficticios. Si algo falla al instalar, también puedes reportarlo.

Copia este mensaje en Codex desde la computadora de prueba y comparte con él [esta guía](https://github.com/osmelpv/mcp-dot-integration/blob/main/docs/pruebas.md).

> Quiero probar MCP Dot Integration en una instalación aislada. Lee la guía de pruebas del repositorio osmelpv/mcp-dot-integration en GitHub. Revisa los requisitos de mi equipo y usa el paquete de ensayo indicado por el equipo en esa guía. Comprueba su integridad antes de extraerlo. Explícame qué vas a instalar y pide mi autorización antes de hacer cambios. Usa una carpeta nueva dentro de Ubuntu, una cola privada y una sesión nueva de Herdr. Conserva mis proyectos, perfiles, credenciales y sesiones actuales. Si ya existe una instalación, no la sobrescribas. Sigue las instrucciones de primera sesión y solicita permiso antes de activar servicios o enviar la prueba. Al terminar, dime qué funcionó y ofrece cerrar solo la prueba. Si algo falla, prepara un borrador de reporte sin datos personales y enséñamelo antes de publicarlo.

## 2. Comprobar que llega la respuesta

Cuando Codex confirme que la conexión está lista, dile lo siguiente una sola vez.

> Pídele a Gentlemann mediante MCP Dot Integration que cuente las letras de la palabra «luna». Sin abrir archivos ni ejecutar comandos. Avísame en este hilo cuando llegue su respuesta.

- Comprueba si Gentlemann recibe el encargo una sola vez y si Codex te avisa de que son cuatro letras sin que tengas que preguntarle.
- Si aparece un permiso, lee la acción antes de decidir. Si no corresponde al encargo, no lo apruebes.
- Si el aviso no llega, anota cuánto esperaste y qué ves en cada lado. Evita reenviar la misma tarea mientras esté pendiente.

## 3. Reportar lo que falló

[Abre el formulario](https://github.com/osmelpv/mcp-dot-integration/issues/new?template=fallo.yml), escribe un título y sigue las preguntas. Puedes pegar o arrastrar imágenes al campo de capturas. **Todo lo que adjuntes será público.** Recorta u oculta datos personales antes de subir archivos. Nunca adjuntes registros completos, secretos ni conversaciones privadas.

Si tu Codex te ayuda, pídele un borrador y revísalo antes de enviarlo. Usa un reporte por problema. Si el mismo fallo ya está abierto, añade un comentario con lo que observaste. Para confirmar una corrección, vuelve al mismo reporte y cuenta si funcionó.

## Referencia para Codex y mantenimiento

El equipo mantiene esta selección. Quien prueba no tiene que elegir ramas, versiones ni etiquetas.

- [Paquete de ensayo aprobado](https://github.com/osmelpv/mcp-dot-integration/releases/download/v1.0.0-rc.6/mcp-dot-feedback-1.0.0.tar.gz) · [Ficha de la candidata](https://github.com/osmelpv/mcp-dot-integration/releases/tag/v1.0.0-rc.6)
- SHA-256 esperado del archivo comprimido `f36b0cff49c8f86590421bd2b704918f2e7eb16c34d6e1714e8e37e193764513`. Si difiere, detener la instalación.
- Comprobar Python 3.12 o posterior con venv y pip, SQLite 3.35 o posterior, GNU coreutils, OpenSSL y compatibilidad de Node y Pi. El paquete usa las interfaces de Pi 1.6.0. La candidata verifica los paquetes de Gentle Shell 5.4.0 y 5.6.1. Si no reconoce la instalación, registrar la incompatibilidad sin cambiar perfiles, permisos ni modelos.
- En una carpeta privada nueva del sistema de archivos Linux, verificar el archivo, extraerlo y comprobar `sha256sum --quiet -c SHA256SUMS` desde la raíz extraída. Leer `guides/linux-preflight.md`, `SKILL-INSTALL.md` y `guides/first-session.md` antes de instalar. Seguir `guides/dispatch.md` para el envío y `guides/project-link.md` solo si se solicita conservar el vínculo. Si faltan requisitos o el entorno ya está registrado, parar y explicar el motivo.
- Al revisar un reporte, identificar la compilación mediante la evidencia disponible. Si hay dudas, marcarla como desconocida. Clasificar por área, reproducir con datos sintéticos y documentar la corrección y el resultado de la nueva prueba.
