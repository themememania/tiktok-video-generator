# TikTok Video Generator — The Meme Mania

Service Flask qui génère automatiquement des vidéos TikTok 9:16 à partir d'images produits Etsy.

## API

### POST /generate-video
```json
{
  "image_urls": ["https://i.etsystatic.com/..."],
  "shop_url": "TheMemeMania.etsy.com",
  "listing_id": "4431043746"
}
```
**Réponse :**
```json
{
  "success": true,
  "video_url": "https://tiktok-video-generator.up.railway.app/video/xxx.mp4",
  "listing_id": "4431043746"
}
```

### GET /health
Vérifie que le service est actif.

### GET /video/<filename>
Retourne le fichier MP4 généré.

## Déploiement Railway
1. Push ce repo sur GitHub
2. Nouveau projet Railway → Deploy from GitHub
3. Sélectionner ce repo
4. Railway détecte automatiquement nixpacks.toml
