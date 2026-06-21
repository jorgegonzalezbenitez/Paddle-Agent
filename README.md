# Agente IA para Gestión de Club de Pádel

Agente conversacional autónomo que gestiona las reservas y cancelaciones de pistas de pádel de un club en lenguaje natural. El usuario interactúa directamente a través de Telegram, sin formularios ni interfaces intermedias — el agente entiende la solicitud, consulta la base de datos y ejecuta la acción correspondiente.

---

## ¿Qué hace?

- Gestiona reservas y cancelaciones de pistas en lenguaje natural
- Accede directamente a la base de datos para consultar disponibilidad y confirmar operaciones
- Responde al usuario vía Telegram en tiempo real
- Maneja el contexto de la conversación para resolver solicitudes ambiguas o incompletas

---

## Arquitectura

El sistema se apoya en tres piezas principales:

**LLM + ingeniería de prompts**
El modelo de lenguaje interpreta la intención del usuario y decide qué acción ejecutar. El diseño del prompt es clave para que el agente distinga correctamente entre una reserva, una cancelación o una consulta de disponibilidad.

**Herramientas MCP**
El agente dispone de un conjunto de herramientas que le permiten interactuar con la base de datos — consultar disponibilidad, crear reservas y cancelar — sin que el usuario tenga que salir de la conversación.

**Telegram API**
Canal de comunicación principal. El usuario envía mensajes de texto y recibe confirmaciones directamente en Telegram.

---

## Tecnologías

Python · LLM · Herramientas MCP · Telegram API · Bases de datos · Ingeniería de prompts


