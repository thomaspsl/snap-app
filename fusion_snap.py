import os
import shutil  # Permet de copier les fichiers sans overlay rapidement
from PIL import Image
from moviepy import VideoFileClip, ImageClip, CompositeVideoClip

# --- CONFIGURATION ---
DOSSIER_SOURCE = '.'  
DOSSIER_SORTIE = './rendus_finals'

def appliquer_date_origine(chemin_source, chemin_cible):
    """Récupère la date d'accès et de modification du fichier source et l'applique au cible"""
    try:
        stat_source = os.stat(chemin_source)
        # os.utime modifie de force la date d'accès (atime) et de modification (mtime)
        os.utime(chemin_cible, (stat_source.st_atime, stat_source.st_mtime))
    except Exception as e:
        print(f"⚠️ Impossible de copier la date d'origine pour {os.path.basename(chemin_cible)} : {e}")

def charger_et_fusionner():
    if not os.path.exists(DOSSIER_SORTIE):
        os.makedirs(DOSSIER_SORTIE)
        print(f"Dossier de sortie créé : {DOSSIER_SORTIE}")

    fichiers = os.listdir(DOSSIER_SOURCE)
    
    # Initialisation des compteurs pour le bilan final
    stats = {
        "photos_avec_overlay": 0,
        "photos_sans_overlay": 0,
        "videos_avec_overlay": 0,
        "videos_sans_overlay": 0,
        "erreurs": 0
    }
    
    # 1. Recenser tous les overlays (.png)
    overlays = {}
    for f in fichiers:
        if f.endswith('-overlay.png'):
            prefixe = f.replace('-overlay.png', '')
            overlays[prefixe] = f

    print(f"Nombre d'overlays détectés dans les sources : {len(overlays)}\n" + "-"*50)
    
    # 2. Traiter les fichiers "main"
    for f in fichiers:
        prefixe_main = None
        est_video = False
        
        if f.endswith('-main.jpg'):
            prefixe_main = f.replace('-main.jpg', '')
            est_video = False
        elif f.endswith('-main.mp4'):
            prefixe_main = f.replace('-main.mp4', '')
            est_video = True
            
        # Si on a trouvé un fichier main valide
        if prefixe_main:
            chemin_main = os.path.join(DOSSIER_SOURCE, f)
            
            # --- CAS OÙ IL Y A UN OVERLAY COMPATIBLE ---
            if prefixe_main in overlays:
                chemin_overlay = os.path.join(DOSSIER_SOURCE, overlays[prefixe_main])
                
                # --- Traitement Photo avec Overlay ---
                if not est_video:
                    nom_final = f"{prefixe_main}-final.jpg"
                    chemin_sortie = os.path.join(DOSSIER_SORTIE, nom_final)
                    print(f"📸 Fusion Photo : {f}...")
                    
                    try:
                        img_main = Image.open(chemin_main).convert("RGBA")
                        img_overlay = Image.open(chemin_overlay).convert("RGBA")
                        
                        if img_main.size != img_overlay.size:
                            img_overlay = img_overlay.resize(img_main.size, Image.Resampling.LANCZOS)
                        
                        img_fusionnee = Image.alpha_composite(img_main, img_overlay)
                        img_finale_rgb = img_fusionnee.convert("RGB")
                        img_finale_rgb.save(chemin_sortie, "JPEG", quality=95)
                        
                        # Conservation de la date d'origine
                        appliquer_date_origine(chemin_main, chemin_sortie)
                        
                        print(f"✔ Photo sauvegardée (avec overlay) : {nom_final}")
                        stats["photos_avec_overlay"] += 1
                    except Exception as e:
                        print(f"❌ Erreur photo {f} : {e}")
                        stats["erreurs"] += 1
                        
                # --- Traitement Vidéo avec Overlay ---
                else:
                    nom_final = f"{prefixe_main}-final.mp4"
                    chemin_sortie = os.path.join(DOSSIER_SORTIE, nom_final)
                    print(f"🎬 Rendu Vidéo (patience...) : {f}...")
                    
                    try:
                        video_clip = VideoFileClip(chemin_main)
                        
                        overlay_clip = (ImageClip(chemin_overlay)
                                        .with_duration(video_clip.duration)
                                        .with_position(("center", "center")))
                        
                        if overlay_clip.size != video_clip.size:
                            overlay_clip = overlay_clip.resized(video_clip.size)
                        
                        video_finale = CompositeVideoClip([video_clip, overlay_clip])
                        
                        video_finale.write_videofile(
                            chemin_sortie, 
                            codec="libx264", 
                            audio_codec="aac",
                            logger=None
                        )
                        
                        video_clip.close()
                        overlay_clip.close()
                        video_finale.close()
                        
                        # Conservation de la date d'origine
                        appliquer_date_origine(chemin_main, chemin_sortie)
                        
                        print(f"✔ Vidéo sauvegardée (avec overlay) : {nom_final}")
                        stats["videos_avec_overlay"] += 1
                    except Exception as e:
                        print(f"❌ Erreur vidéo {f} : {e}")
                        stats["erreurs"] += 1
            
            # --- CAS OÙ IL N'Y A PAS D'OVERLAY ---
            else:
                extension = ".mp4" if est_video else ".jpg"
                nom_final = f"{prefixe_main}-final{extension}"
                chemin_sortie = os.path.join(DOSSIER_SORTIE, nom_final)
                
                type_media = "🎬 Vidéo" if est_video else "📸 Photo"
                print(f"{type_media} sans overlay détectée. Copie directe...")
                
                try:
                    shutil.copy2(chemin_main, chemin_sortie)
                    # Sécurité supplémentaire pour forcer la date d'origine
                    appliquer_date_origine(chemin_main, chemin_sortie)
                    print(f"✔ Transféré directement : {nom_final}")
                    if est_video:
                        stats["videos_sans_overlay"] += 1
                    else:
                        stats["photos_sans_overlay"] += 1
                except Exception as e:
                    print(f"❌ Erreur lors de la copie de {f} : {e}")
                    stats["erreurs"] += 1

    # --- AFFICHAGE DU BILAN FINAL (SIMPLIFIÉ) ---
    total_fichiers = (stats["photos_avec_overlay"] + 
                      stats["photos_sans_overlay"] + 
                      stats["videos_avec_overlay"] + 
                      stats["videos_sans_overlay"])

    print("\n" + "="*50)
    print(" 🏁 TRAITEMENT TERMINÉ AVEC SUCCÈS ! ")
    print("="*50)
    print(f"📁 Dossier cible : {DOSSIER_SORTIE}")
    print(f"📊 Nombre TOTAL d'éléments créés : {total_fichiers} fichiers")
    print("-"*50)
    print(f"   📸 Photos avec filtre appliqué : {stats['photos_avec_overlay']}")
    print(f"   📸 Photos d'origine copiées    : {stats['photos_sans_overlay']}")
    print(f"   🎬 Vidéos avec filtre appliqué : {stats['videos_avec_overlay']}")
    print(f"   🎬 Vidéos d'origine copiées    : {stats['videos_sans_overlay']}")
    
    if stats["erreurs"] > 0:
        print("-"*50)
        print(f"   ⚠️  Nombre de fichiers en échec : {stats['erreurs']}")
    print("="*50 + "\n")

if __name__ == "__main__":
    charger_et_fusionner()