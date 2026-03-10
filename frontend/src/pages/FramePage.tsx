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

const TIMER_PRESETS = [
  { label: "30s", seconds: 30 },
  { label: "1m", seconds: 60 },
  { label: "5m", seconds: 300 },
  { label: "10m", seconds: 600 },
  { label: "30m", seconds: 1800 },
  { label: "1h", seconds: 3600 },
];

function FramePage() {
  const navigate = useNavigate();
  const [settings, setSettings] = useState<Settings | null>(null);
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [galleries, setGalleries] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPhoto, setSelectedPhoto] = useState<Photo | null>(null);
  const [showTimerPanel, setShowTimerPanel] = useState(false);
  const [localTimer, setLocalTimer] = useState<number>(300);
  const [localContinuous, setLocalContinuous] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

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
        setLocalTimer(settingsData.timer_seconds ?? 300);
        setLocalContinuous(settingsData.display_continuous_image ?? false);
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

  const saveTimerSettings = async () => {
    setSaving(true);
    try {
      await fetch("/api/settings/update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...settings,
          timer_seconds: localTimer,
          display_continuous_image: localContinuous,
        }),
      });
      setSettings((prev) => prev ? { ...prev, timer_seconds: localTimer, display_continuous_image: localContinuous } : prev);
      setSaved(true);
      setTimeout(() => {
        setSaved(false);
        setShowTimerPanel(false);
      }, 1200);
    } catch (err) {
      console.error("Failed to save settings:", err);
    } finally {
      setSaving(false);
    }
  };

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
              <a href={`/gallery/${encodeURIComponent(settings.displayed_gallery)}`}>
              <h2 className="text-[22px] text-[#322D28] flex items-center gap-2">
                {settings.displayed_gallery}
              </h2>
              </a>
              <p className="text-[#322D28] text-sm opacity-70">{photos.length} photos</p>
            </div>

            <div className="flex gap-3">
              {photos.length > 0 && (
                <div className="flex-1 cursor-pointer" onClick={() => setSelectedPhoto(photos[0])}>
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
                    className="w-full aspect-square object-cover rounded-[16px] cursor-pointer"
                    onClick={() => setSelectedPhoto(photo)}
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

            <div className="flex flex-col gap-3 mt-4">
              <div className="flex items-center justify-between">
                <h3 className="text-[18px] text-[#322D28]">Current image displayed</h3>
                <button
                  onClick={() => setShowTimerPanel((v) => !v)}
                  className="px-3 py-1 rounded-full text-sm text-[#322D28] border border-[#322D28]/40"
                  style={{ backgroundColor: bgColorDark }}
                >
                  Set timer
                </button>
              </div>

              {showTimerPanel && (
                <div className="rounded-[16px] p-4 flex flex-col gap-4 border border-[#322D28]/15" style={{ backgroundColor: bgColorDark }}>
                  <div className="flex flex-col gap-2">
                    <p className="text-sm text-[#322D28] font-medium">Photo duration</p>
                    <div className="flex flex-wrap gap-2">
                      {TIMER_PRESETS.map((preset) => (
                        <button
                          key={preset.seconds}
                          onClick={() => setLocalTimer(preset.seconds)}
                          className={`px-3 py-1.5 rounded-full text-sm border transition-colors ${
                            localTimer === preset.seconds
                              ? "bg-[#322D28] text-white border-[#322D28]"
                              : "text-[#322D28] border-[#322D28]/40 bg-transparent"
                          }`}
                        >
                          {preset.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <p className="text-sm text-[#322D28]">Always display this image</p>
                    <button
                      onClick={() => setLocalContinuous((v) => !v)}
                      className={`relative w-11 h-6 rounded-full transition-colors ${localContinuous ? "bg-[#322D28]" : "bg-[#322D28]/25"}`}
                    >
                      <span
                        className={`absolute top-1 left-0 w-4 h-4 rounded-full bg-white transition-transform ${localContinuous ? "translate-x-6" : "translate-x-1"}`}
                      />
                    </button>
                  </div>

                  <button
                    onClick={saveTimerSettings}
                    disabled={saving || saved}
                    className="w-full py-2 rounded-full text-sm font-medium transition-colors"
                    style={{ backgroundColor: saved ? "#6aaa6a" : "#322D28", color: "white", opacity: saving ? 0.7 : 1 }}
                  >
                    {saved ? "Saved!" : saving ? "Saving..." : "Save"}
                  </button>
                </div>
              )}

              {currentImage && (
                <div className="relative flex items-center justify-center cursor-pointer" onClick={() => setSelectedPhoto(currentImage)}>
                  <img
                    src={`/api/galleries/${encodeURIComponent(settings.displayed_gallery)}/photos/${encodeURIComponent(currentImage.filename)}?style=original`}
                    alt={currentImage.filename}
                    className="w-full max-w-[300px] aspect-[3/4] object-cover rounded-[20px]"
                  />
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {selectedPhoto && settings?.displayed_gallery && (
        <div
          className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4"
          onClick={() => setSelectedPhoto(null)}
        >
          <div
            className="relative max-w-lg w-full"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setSelectedPhoto(null)}
              className="absolute -top-12 right-0 text-white p-2"
            >
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
                <path d="M18 6L6 18M6 6l12 12" stroke="white" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </button>
            <img
              src={`/api/galleries/${encodeURIComponent(settings.displayed_gallery)}/photos/${encodeURIComponent(selectedPhoto.filename)}?style=original`}
              alt={selectedPhoto.filename}
              className="w-full rounded-[20px] object-contain max-h-[70vh]"
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default FramePage;
