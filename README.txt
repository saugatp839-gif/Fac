VERCEL /order API

Upload the CONTENTS of this project folder to the root of a Vercel project.

Required project files:
- bot2.py
- api/order.py
- vercel.json
- requirements.txt

Example:
https://YOUR-DOMAIN/order?email=you@example.com&coin=ltc

Multiple coins (maximum 3 per request):
https://YOUR-DOMAIN/order?email=you@example.com&coin=ltc,doge,eth

Behavior:
- Logs into the target website using the supplied email.
- Makes one claim attempt per requested coin.
- Returns JSON.
- It does not run the original endless Termux loop.

Important:
- This API uses the original website automation logic from bot2.py.
- A successful deployment does not guarantee the target website will accept the login/claim.
- Keep the endpoint private or add authentication before sharing it publicly.
