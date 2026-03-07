import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import TabNav from "../components/TabNav";
import { useBodyBackground } from "../hooks/useBodyBackground";
import { getGalleryColor, getGalleryColorDark, defaultColor } from "../utils/galleryColors";

interface Photo {
  filename: string;
  gallery: string;
  style: string;
  uploaded: string;
}

interface Settings {
  displayed_gallery: string;
  displayed_image: string;
  displayed_style: string;
  timer_seconds: number;
  display_continuous_image: boolean;
}

function FramePage() {
  const navigate = useNavigate();
  const [settings, setSettings] = useState<Settings | null>(null);
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [galleries, setGalleries] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  const bgColor = settings?.displayed_gallery 
    ? getGalleryColor(settings.displayed_gallery, galleries)
    : defaultColor;

  const bgColorDark = settings?.displayed_gallery 
    ? getGalleryColorDark(settings.displayed_gallery, galleries)
    : defaultColor;

  useBodyBackground(bgColor);

  useEffect(() => {
    fetch("/api/galleries")
      .then((res) => res.json())
      .then((data) => {
        const galleryList = data?.galleries ?? [];
        setGalleries(galleryList);
        return fetch("/api/settings");
      })
      .then((res) => res.json())
      .then((settingsData: Settings) => {
        setSettings(settingsData);
        if (settingsData.displayed_gallery) {
          return fetch(`/api/galleries/${encodeURIComponent(settingsData.displayed_gallery)}/photos`)
            .then((res) => res.json())
            .then((data) => {
              const photoList = data?.photos ?? [];
              setPhotos(photoList.filter((p: Photo) => p.style === "original"));
            });
        }
      })
      .catch((err) => console.error("Failed to fetch data:", err))
      .finally(() => setLoading(false));
  }, []);

  const displayedPhotos = photos.slice(0, 3); 
  const currentImage = settings?.displayed_image 
    ? photos.find(p => p.filename.startsWith(settings.displayed_image)) 
    : photos[0];


  const galleryExists = settings?.displayed_gallery && galleries.includes(settings.displayed_gallery);

  return (
    <div className="min-h-screen px-4 py-8 flex flex-col" style={{ backgroundColor: bgColor }}>
      <TabNav />

      <div className="flex-1 w-full mt-8">
        {loading ? (
          <div className="flex justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-4 border-beige border-t-black"></div>
          </div>
        ) : !galleryExists ? (
          <div className="flex flex-col items-center gap-4 mt-12">
            <p className="text-[#322D28] opacity-50">No gallery selected</p>
            <button 
              onClick={() => navigate("/gallery")}
              className="px-6 py-3 bg-[#E4ECC9] rounded-full text-[#322D28] border border-[#322D28]"
            >
              Select Gallery
            </button>
          </div>
        ) : (
          <div className="flex flex-col gap-6">
            <div>
              <h2 className="text-[22px] text-[#322D28] flex items-center gap-2">
                {settings.displayed_gallery} 
              </h2>
              <p className="text-[#322D28] text-sm opacity-70">{photos.length} photos</p>
            </div>

            <div className="flex gap-3">
              {photos.length > 0 && (
                <div className="flex-1">
                  <img
                    src={`/api/galleries/${encodeURIComponent(settings.displayed_gallery)}/photos/${encodeURIComponent(photos[0].filename)}?style=original`}
                    alt={photos[0].filename}
                    className="w-full aspect-[3/4] object-cover rounded-[20px]"
                  />
                </div>
              )}

              <div className="flex flex-col gap-3 w-[100px] justify-evenly">
                {displayedPhotos.slice(1, 3).map((photo) => (
                  <img
                    key={photo.filename}
                    src={`/api/galleries/${encodeURIComponent(settings.displayed_gallery)}/photos/${encodeURIComponent(photo.filename)}?style=original`}
                    alt={photo.filename}
                    className="w-full aspect-square object-cover rounded-[16px]"
                  />
                ))}
                <button 
                  onClick={() => navigate(`/gallery/${encodeURIComponent(settings.displayed_gallery)}`)}
                  className="w-full aspect-square rounded-[16px] flex items-center justify-center text-[#322D28]"
                  style={{ backgroundColor: bgColorDark }}
                >
                  + Add
                </button>
              </div>
            </div>

            <div className="flex flex-col gap-3 mt-4 ">
              <h3 className="text-[18px] text-[#322D28]">Current image displayed</h3>
              {currentImage && (
                <div className="relative flex items-center justify-center">
                  <img
                    src={`/api/galleries/${encodeURIComponent(settings.displayed_gallery)}/photos/${encodeURIComponent(currentImage.filename)}?style=original`}
                    alt={currentImage.filename}
                    className="w-full max-w-[300px] aspect-[3/4] object-cover rounded-[20px]"
                  />
                  <button 
                    className="absolute bottom-4 left-1/2 -translate-x-1/2 px-6 py-2 bg-white/80 rounded-full text-[#322D28] text-sm backdrop-blur-sm"
                  >
                    Edit
                  </button>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default FramePage;
