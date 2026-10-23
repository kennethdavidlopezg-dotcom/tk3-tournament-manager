# Plan de Proyecto: TK3 – KO Tournament Manager
**Curso 2026–2027 · Optativa · Proyecto 02**

**Periodo:** viernes 23 de octubre – miércoles 2 de diciembre de 2026  
**Entrega final:** miércoles 02/12/2026  
**Duración:** 4 fases de trabajo incremental

---

## 1. Resumen del proyecto

Desarrollar una aplicación web completa para **crear y gestionar torneos de eliminación directa (KO)**.

### Funcionalidades principales
- Gestión de participantes (nick + logo, activar/desactivar)
- Creación de torneos y generación de cuadro (bracket) aleatorio
- Soporte de BYE cuando el número de participantes no sea potencia de 2
- Registro de resultados de combates y avance automático/manual de rondas
- Obtención de un campeón
- Consulta de estadísticas (victorias/derrotas) e historial de combates
- Persistencia real en Supabase (Postgres)

### Arquitectura
| Capa              | Tecnología     | Responsabilidad                                      |
|-------------------|----------------|------------------------------------------------------|
| Frontend          | Angular        | Interfaz, formularios, navegación, presentación      |
| Backend           | Python (API REST) | Reglas de negocio, validación, lógica de torneo   |
| Base de datos     | Supabase (Postgres) | Persistencia de participantes, torneos, combates     |

**Comunicación:** Angular → HTTP/JSON → API Python → Supabase REST API / Postgres

---

## 2. Objetivos de aprendizaje

Al finalizar el alumno debe ser capaz de:
1. Explicar el recorrido completo de la información (UI → API → DB).
2. Justificar la separación de responsabilidades.
3. Demostrar un flujo completo desde la creación de participantes hasta el campeón y los informes.
4. Mantener datos persistentes tras reiniciar la aplicación.

---

## 3. Plan por fases

### Fase 1 · Base del proyecto y participantes
**Periodo:** 23 – 30 de octubre de 2026

#### Objetivo
Tener la arquitectura base funcionando y la gestión completa de participantes.

#### Tareas técnicas
- [x] Configurar proyecto Angular (estructura de carpetas, routing básico)
- [x] Configurar backend Python (FastAPI o Flask + CORS)
- [x] Crear base de datos en Supabase y conexión desde Python
- [x] Modelo `Participante` (id, nick, logo, activo, fechas)
- [x] Endpoints CRUD:
  - `GET /participantes`
  - `POST /participantes`
  - `PUT /participantes/{id}`
  - `PATCH /participantes/{id}/activar` y `/desactivar`
- [x] Componentes Angular:
  - Lista de participantes (con filtro activo/inactivo)
  - Formulario de alta/edición
  - Visualización del logo
- [x] Servicio Angular para comunicación con la API
- [x] Validaciones básicas (nick único, campos obligatorios)

#### Resultado esperado al finalizar
- Crear, editar, activar y desactivar participantes.
- Los datos se conservan al reiniciar backend y frontend.
- La interfaz distingue claramente participantes activos e inactivos.

#### Preguntas de control de fase
1. ¿Qué funciona?
2. ¿Qué responsabilidad tiene cada parte del sistema?
3. ¿Qué queda pendiente?

---

### Fase 2 · Creación de torneos y cuadro KO
**Periodo:** 2 – 13 de noviembre de 2026

#### Objetivo
Crear torneos, seleccionar participantes activos y generar el cuadro inicial de enfrentamientos.

#### Tareas técnicas
- [x] Modelos:
  - `Torneo` (id, nombre, estado, fecha_creación…)
  - `ParticipanteTorneo` (relación muchos a muchos)
  - `Combate` / `Enfrentamiento` (ronda, posición, participante1, participante2, ganador, estado)
- [x] Lógica de generación de bracket:
  - Solo participantes activos
  - Emparejamiento aleatorio
  - Cálculo de BYEs cuando el número no es potencia de 2
  - Generación de la primera ronda
- [x] Endpoints:
  - `POST /torneos` (crear + seleccionar participantes)
  - `GET /torneos` y `GET /torneos/{id}`
  - `POST /torneos/{id}/generar-cuadro`
- [x] Componentes Angular:
  - Formulario de creación de torneo
  - Selector de participantes activos
  - Visualización del cuadro (primera ronda)
  - Vista de detalle de torneo

#### Resultado esperado al finalizar
- Crear un torneo con ≥ 2 participantes activos.
- Generar el cuadro aleatorio con BYEs si es necesario.
- Mostrar la primera ronda.
- Todo queda persistido en base de datos.

#### Preguntas de control de fase
1. ¿Qué funciona?
2. ¿Qué responsabilidad tiene cada parte del sistema?
3. ¿Qué queda pendiente?

---

### Fase 3 · Resultados, avance de rondas y campeón
**Periodo:** 16 – 20 de noviembre de 2026

#### Objetivo
Completar un torneo de principio a fin: registrar ganadores, avanzar rondas y declarar campeón.

#### Tareas técnicas
- [x] Endpoint para registrar resultado de un combate
  - Validar que el ganador sea uno de los dos participantes
  - Actualizar estado del combate
- [x] Lógica de avance de ronda:
  - Solo cuando todos los combates de la ronda están resueltos
  - Generar la siguiente ronda respetando el orden del cuadro
  - Manejo correcto de BYEs (pase automático)
- [x] Estado final del torneo (`en_curso`, `finalizado`)
- [x] Bloqueo de modificaciones una vez finalizado
- [x] Componentes Angular:
  - Interfaz para registrar ganador
  - Actualización visual del cuadro en tiempo real
  - Indicador de campeón

#### Resultado esperado al finalizar
- Registrar resultados de todos los combates.
- Avanzar automáticamente (o mediante acción) hasta obtener un campeón.
- El torneo queda finalizado y no admite más cambios.
- Datos coherentes y sin duplicados de rondas.

#### Preguntas de control de fase
1. ¿Qué funciona?
2. ¿Qué responsabilidad tiene cada parte del sistema?
3. ¿Qué queda pendiente?

---

### Fase 4 · Informes, revisión y entrega
**Periodo:** 23 de noviembre – 2 de diciembre de 2026

#### Objetivo
Cerrar la aplicación, añadir informes, corregir errores y preparar la demostración final.

#### Tareas técnicas
- [ ] Endpoints de informes:
  - Estadísticas por participante (victorias / derrotas)
  - Historial de combates de un torneo
  - (Opcional) Número de torneos ganados
- [ ] Componentes de informes y historial
- [ ] Mejora de UX:
  - Mensajes de carga y error
  - Estados vacíos
  - Navegación coherente
  - Diseño visual limpio
- [ ] Pruebas del recorrido completo (incluyendo caso con BYE)
- [ ] Revisión de persistencia (reiniciar y verificar datos)
- [ ] Organización del código y limpieza
- [ ] Grabación del vídeo de entrega (≥ 5 minutos)

#### Calendario interno de la fase
| Periodo          | Actividad                                      |
|------------------|------------------------------------------------|
| Hasta 27/11      | Informes básicos + revisión funcional          |
| 30/11 – 02/12    | Correcciones, comprobaciones, grabación y entrega |

#### Resultado esperado al finalizar
- Aplicación completa y funcional.
- Informes de estadísticas e historial.
- Vídeo de demostración listo.

---

## 4. Estructura de carpetas recomendada (orientativa)

```
tk3-tournament-manager/
├── frontend/                 # Angular
│   ├── src/
│   │   ├── app/
│   │   │   ├── components/
│   │   │   ├── services/
│   │   │   ├── models/
│   │   │   └── ...
│   └── ...
├── backend/                  # Python
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── services/         # Lógica de negocio (bracket, avance…)
│   │   ├── schemas/
│   │   └── main.py
│   └── requirements.txt
└── database/                 # Scripts SQL / migraciones
    └── schema.sql
```

---

## 5. Decisiones técnicas importantes a tomar

| Decisión                    | Opciones recomendadas                          | Notas |
|-----------------------------|------------------------------------------------|-------|
| Framework backend           | FastAPI o Flask                                | FastAPI facilita validación y documentación |
| Cliente de BD               | supabase-py                                    | Cliente Python oficial para Supabase |
| Gestión de estados          | Enums en backend + TypeScript en frontend      | Evitar strings mágicos |
| Generación de bracket       | Algoritmo propio o librería ligera             | Documentar bien el manejo de BYEs |
| Subida de logos             | Base64 o almacenamiento en carpeta + URL       | Decidir al inicio de Fase 1 |
| Autenticación               | No requerida (proyecto de clase)               | — |

---

## 6. Criterios de evaluación (recordatorio)

| Criterio                     | Qué se valora                                      |
|------------------------------|----------------------------------------------------|
| Presentación del proyecto    | Claridad del problema y finalidad                  |
| Arquitectura general         | Diferenciación frontend / backend / BD             |
| Diseño y usabilidad          | Navegación, estados y cuadro claros                |
| Funcionamiento completo      | Flujo participantes → campeón → informes           |
| Persistencia                 | Datos reales en Supabase                           |
| Organización interna         | Separación correcta de responsabilidades           |
| Claridad de la exposición    | Explicación ordenada y comprensible                |
| Requisitos formales          | Vídeo ≥ 5 min, narración + pantalla                |

**Prioridad:** aplicación completa y comprendida > ampliaciones incompletas.

---

## 7. Contenido mínimo del vídeo de entrega (5+ minutos)

1. **Presentación y arquitectura**  
   Qué resuelve TK3 y el papel de Angular, Python y Supabase.

2. **Recorrido completo**  
   - Gestionar participantes (activar/desactivar)  
   - Crear torneo y seleccionar activos  
   - Generar cuadro (incluir caso con BYE)  
   - Registrar ganadores y avanzar rondas  
   - Mostrar campeón

3. **Informes y persistencia**  
   Estadísticas, historial y demostración de que los datos sobreviven al reinicio.

4. **Organización y decisiones**  
   Estructura del proyecto y justificación de la separación de responsabilidades.

5. **Balance final**  
   Principal dificultad y una posible mejora futura.

---

## 8. Consejos de trabajo

- Trabaja de forma **incremental**: no avances a la siguiente fase sin tener estable la anterior.
- Al final de cada fase responde mentalmente a las tres preguntas de control.
- Prioriza la **coherencia de datos** y las **reglas de negocio en el backend**.
- Documenta (aunque sea con comentarios) las decisiones importantes del algoritmo de bracket.
- Prueba siempre con números de participantes que no sean potencia de 2 (3, 5, 6, 7…) para validar BYEs.
- Deja margen al final para grabar el vídeo con calma.

---

**¡Éxito con el proyecto!**  
Mantén el foco en una aplicación funcional, coherente y que puedas explicar con claridad.
