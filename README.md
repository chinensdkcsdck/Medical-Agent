# MedicalAgent Pro MVP

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API

`POST /api/chat`

Example:

```json
{
  "session_id": "session_001",
  "message": "我头疼三天了，还恶心，应该挂什么科？"
}
```
