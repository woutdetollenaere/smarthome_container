# Gebruik een lichte en officiële Python-runtime als basisimage.
# Dit is de eerste stap en zal de basisimage downloaden.
FROM python:3.9-slim

# Stel de werkdirectory in de container in.
# Dit zorgt ervoor dat alle commando's hierna in deze map worden uitgevoerd.
WORKDIR /app

# Kopieer ALLEEN het requirements.txt-bestand.
# Dit is de cruciale stap voor caching. Docker herkent dat dit de enige verandering is.
COPY requirements.txt ./

# Installeer de afhankelijkheden uit requirements.txt.
# Deze stap wordt alleen opnieuw uitgevoerd als het bestand requirements.txt is gewijzigd.
# Als je alleen je Python-code wijzigt, wordt deze laag uit de cache geladen,
# wat de bouwtijd enorm verkort.
RUN pip install --no-cache-dir -r requirements.txt

# Kopieer de rest van je applicatiebestanden naar de werkdirectory.
# Deze stap verbreekt de cache van de vorige stap niet als je code verandert,
# waardoor je de dure pip install-stap overslaat.
COPY . .

# Stel de poort in waarop je applicatie luistert.
EXPOSE 8080

# Dit is het commando dat wordt uitgevoerd wanneer de container start.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
