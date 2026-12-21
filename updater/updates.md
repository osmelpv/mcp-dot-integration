# Actualizaciones de MCP Dot Feedback en Codex

La skill de Codex revisa el catálogo en su primera activación en una conversación. El usuario puede pedir una comprobación en cualquier momento. No se instala un servicio residente. Si el usuario no responde o no hay conexión, se conserva la versión existente. La pregunta ofrece actualizar ahora, recordar en 24 horas u omitir esta distribución. La respuesta se vincula a la versión y a la huella del archivo.

## Activar el canal una vez

Si se interrumpe el alta, check informa incomplete. Si retry_original_init es true, repite init con el mismo entorno, catálogo y canal. Si es false, conserva la instalación y revisa el selector anterior sin sobrescribirlo.

Usa una instalación de confianza en Linux o WSL. Verifica el paquete de forma independiente antes de ejecutar su instalador. Desde el directorio extraído, si ya tienes el entorno virtual del producto, consérvalo. Para una primera instalación usa `sh install.sh`. Instala la skill en un directorio de skills de Codex existente y privado con `sh install.sh --skill install "$SKILLS"`, o usa `--skill update` para actualizar una copia gestionada anterior. Abre una conversación que use la skill actualizada.

Configura el catálogo desde la skill instalada. Establece VENV con la ruta absoluta al entorno virtual existente del producto. Usa CATALOGO para la ruta absoluta a un archivo local latest.json o para una URL HTTPS de confianza que termine en /latest.json. El catálogo y los paquetes comparten directorio. La configuración no cambia un servicio activo.

```sh
GESTOR="$SKILLS/mcp-dot-feedback/resources/update.py"
python3 -IB "$GESTOR" init --venv "$VENV" --feed "$CATALOGO"
python3 -IB "$GESTOR" check
```

La opción explícita `--preview` de init habilita candidatas. Sin ella solo se ofrecen versiones estables. Una instalación nueva sin canal configurado no realiza conexiones. Para la evaluación local se puede usar el catálogo de prueba junto al paquete descargado y una versión anterior en un entorno desechable.

Usa en adelante el lanzador indicado por init, en `~/.local/share/mcp-dot-feedback/updates/current/venv/bin/dot-feedback`. Ajusta una sola vez cualquier referencia al ejecutable anterior. La ruta antigua sigue apuntando al entorno original. La primera versión importada conserva su entorno virtual, así que no lo borres. Cada versión nueva queda en un directorio separado. El directorio current apunta a la seleccionada. La activación cambia el enlace de forma atómica tras verificar la descarga, instalar en paralelo, probar la CLI y preparar una copia de la skill y del supervisor.

## Distribución y límites

El mantenedor coloca un archivo mcp-dot-feedback-VERSION.tar.gz y su latest.json en un origen bajo su control. El catálogo contiene product, version, sha256 y summary. El resumen es texto breve en una línea. Se rechazan redirecciones y cambios de versión o de huella entre la oferta y la instalación. El hash comprueba la integridad frente al catálogo. La confianza depende del origen configurado y de sus permisos. No se incluye una firma independiente del editor. Este paquete de evaluación no establece un canal público.

El usuario debe confirmar cada actualización. Si el equipo está ocupado, Codex pospone la activación. El comprobador no inspecciona procesos ajenos. El operador debe comprobar la inactividad antes de usar --idle. Si falla la preparación, current sigue apuntando a la versión anterior. Si falla la comprobación posterior al cambio, el selector vuelve automáticamente a la anterior. Para revertir una activación correcta con el producto inactivo, usa `python3 -IB "$GESTOR" rollback --confirm VERSION_ANTERIOR`.

Los servicios en ejecución conservan su código hasta un relevo controlado. La copia nueva del supervisor queda preparada en current/supervisor y la skill en current/skills. Para actualizar la skill registrada se usa el instalador de current/mcp-dot-feedback y la ruta original de skills. Se mantienen los controles de propiedad. El gestor no sustituye colas, autorizaciones, perfiles, sesiones ni Engram. El proceso no incluye migraciones de datos ni reinicio del supervisor. Conserva los directorios de las versiones mientras puedan estar en uso.

## Beta 0.9.0b1

Para migrar desde post5, usa el gestor externo de este directorio verificado contra el commit de la beta. Conserva el entorno anterior. Para una instalación sin configurar, usa init con --preview y el catálogo HTTPS del canal preview. Usa check --github-commit SHA_COMPLETO y conserva ese mismo argumento al responder a la oferta. El parámetro fija el origen de esa operación sin cambiar la configuración permanente. Comprueba la huella antes de aplicar. Esta ruta solo admite betas 0.x. La nueva distribución prepara ambas skills en el directorio privado de la versión. La activación del supervisor y el registro de skills se hacen aparte.

El ensayo aislado cubre arranque con catálogo sintético, actualización y reversión. Se necesita un perfil privado con capacidad de bloqueo y un proveedor autorizado para el uso real. No uses resultados privados en las pruebas. La entrega a un hilo inactivo requiere confirmación independiente.
