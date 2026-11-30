# Seguridad

## Avisar de una vulnerabilidad

Usa **Security → Report a vulnerability** en este repositorio (aviso privado de GitHub).
No abras un *issue* público.

## Modelo de seguridad

Hackalendario es un sitio estático: no hay servidor de aplicación, base de datos ni cuentas de usuario.
Un visitante solo puede leer.

| Riesgo | Medida |
| --- | --- |
| Alguien modifica el repositorio o la web | El repositorio es de solo lectura para el público. `main` está protegida: los cambios entran por *pull request* aprobado por el mantenedor |
| Un *pull request* de un tercero roba secretos | Los *secrets* no se exponen a PR desde *forks*. Los workflows usan permisos mínimos (`contents: read` por defecto) y `persist-credentials: false` |
| Una acción de terceros se ve comprometida | Todas las acciones están fijadas a un commit concreto (SHA), no a una etiqueta. Dependabot propone las actualizaciones |
| Un evento malicioso inyecta código en la web | El modelo de datos rechaza marcado (HTML) y caracteres de control en todos los textos y solo admite enlaces `https`. La web vuelve a comprobar el esquema de cada enlace antes de pintarlo |
| La página carga recursos de otro origen | Política de seguridad de contenido (CSP) estricta: solo recursos del propio sitio. Las fuentes tipográficas se sirven desde el propio sitio |
| Enlaces salientes | Todos llevan `rel="noopener noreferrer"`; los de eventos, además, `nofollow` |
| Alguien propone un evento fraudulento | No se aceptan eventos de terceros. Solo fuentes automáticas revisadas |
| El proceso diario escribe algo indebido | El trabajo que lee las fuentes no tiene permiso de escritura. Solo un trabajo aparte puede escribir, únicamente ficheros JSON y únicamente en la rama `data`; `main` no se toca |
| Una fuente devuelve un XML malicioso | Se analiza con `defusedxml`, que rechaza entidades y DTD; la respuesta tiene límite de tamaño y solo se acepta `https` |
| Se filtra un secreto | Ningún paso del proceso diario recibe secretos: las fuentes activas son públicas y no piden credenciales |
| Datos personales | No se recogen. No hay cuentas ni cookies de seguimiento |

## Configuración del repositorio (la aplica el propietario)

- Protección de `main`: PR obligatorio, CI obligatoria, sin *force-push* ni borrado.
- *Settings → Actions → General*: permisos del `GITHUB_TOKEN` en **solo lectura**; aprobación obligatoria para workflows de colaboradores externos.
- *Secret scanning* y *push protection* activados.
- Verificación en dos pasos en la cuenta propietaria.
