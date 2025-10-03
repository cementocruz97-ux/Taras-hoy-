
# Notion Scheduler API

Este proyecto es una API en FastAPI que sincroniza automáticamente tus tareas en Notion:

- Marca "Hoy" para que se programen automáticamente.
- Calcula Inicio y Fin apilando tareas desde las 08:00 am.
- Ordena según el orden en que se hace click en "Hoy".

## Archivos
- `main.py` - Lógica principal
- `requirements.txt` - Dependencias
- `Spacefile` - Config Deta Space
- `.env.example` - Variables de entorno de Notion

## Uso
1. Clona el repo
2. Instala dependencias: `pip install -r requirements.txt`
3. Exporta variables de entorno: NOTION_API_TOKEN y NOTION_DATABASE_ID
4. Ejecuta: `python main.py`
5. Abre `http://127.0.0.1:8000/` para ver que está corriendo.
