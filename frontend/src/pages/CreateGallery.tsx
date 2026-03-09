import { useRef, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import CropModal, { type CropCoords } from "../components/CropModal";

interface PhotoWithCrop {
  file: File;
  previewUrl: string;
  cropCoords?: CropCoords;
  cropped: boolean;
}

interface CreateGalleryProps {
  onClose: () => void;
}

function CreateGallery({ onClose }: CreateGalleryProps) {
  const [name, setName] = useState("");
  const [photos, setPhotos] = useState<PhotoWithCrop[]>([]);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState("");
  const [created, setCreated] = useState(false);
  const [error, setError] = useState("");
  const [cropIndex, setCropIndex] = useState<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    return () => {
      photos.forEach(p => URL.revokeObjectURL(p.previewUrl));
    };
  }, []);

  function handleFilesChange(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    const newPhotos: PhotoWithCrop[] = files.map(file => ({
      file,
      previewUrl: URL.createObjectURL(file),
      cropped: false,
    }));
    setPhotos(prev => [...prev, ...newPhotos]);
    e.target.value = "";
  
    if (files.length > 0) {
      setCropIndex(photos.length)
    }
  }

  function handleCropConfirm(coords: CropCoords) {
    if (cropIndex === null) return;
    
    const nextUncropped = photos.findIndex((p, i) => i > cropIndex && !p.cropped);
    setPhotos(prev => prev.map((p, i) => 
      i === cropIndex ? { ...p, cropCoords: coords, cropped: true } : p
    ));
    
    if (nextUncropped !== -1) {
      setCropIndex(nextUncropped);
    } else {
      setCropIndex(null);
    }
  }

  function handleCropCancel() {
    if (cropIndex !== null) {
      setPhotos(prev => prev.map((p, i) => 
        i === cropIndex ? { ...p, cropped: true } : p
      ));
    }
    setCropIndex(null);
  }

  function removePhoto(index: number) {
    setPhotos(prev => {
      URL.revokeObjectURL(prev[index].previewUrl);
      return prev.filter((_, i) => i !== index);
    });
  }

  async function handleSave() {
    const trimmed = name.trim();
    if (!trimmed) return;
    setLoading(true);
    setError("");

    try {
      const createRes = await fetch(`/api/galleries/${encodeURIComponent(trimmed)}/create`, {
        method: "POST",
      });
      if (!createRes.ok) {
        const data = await createRes.json();
        setError(data.detail || "Failed to create gallery");
        return;
      }

      for (let i = 0; i < photos.length; i++) {
        setProgress(`Uploading ${i + 1} / ${photos.length}...`);
        const form = new FormData();
        form.append("file", photos[i].file);
        
        const crop = photos[i].cropCoords;
        let url = `/api/galleries/${encodeURIComponent(trimmed)}/photos/upload`;
        if (crop) {
          const params = new URLSearchParams({
            crop_left: String(crop.left),
            crop_top: String(crop.top),
            crop_right: String(crop.right),
            crop_bottom: String(crop.bottom),
          });
          url += `?${params}`;
        }
        
        const uploadRes = await fetch(url, { method: "POST", body: form });
        if (!uploadRes.ok) {
          const data = await uploadRes.json();
          setError(`Failed to upload ${photos[i].file.name}: ${data.detail ?? ""}`);
          return;
        }
      }

      setCreated(true);
    } catch {
      setError("Network error");
    } finally {
      setLoading(false);
      setProgress("");
    }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-end z-50" onClick={onClose}>
      <div
        className="bg-background-gallery w-full rounded-t-[30px] px-6 pt-8 pb-12 flex flex-col gap-6"
        onClick={e => e.stopPropagation()}
      >
        <h2 className="text-[22px] text-[#322D28]">New Gallery</h2>

        <input
          className="bg-beige-button rounded-[16px] px-4 py-4 text-[#322D28] outline-none w-full"
          placeholder="Gallery name"
          value={name}
          onChange={e => setName(e.target.value)}
          disabled={created || loading}
          autoFocus
        />

        <div
          className="bg-beige-button rounded-[16px] px-4 py-4 flex items-center justify-between cursor-pointer"
          onClick={() => fileInputRef.current?.click()}
        >
          <span className="text-[#322D28]">
            {photos.length === 0
              ? "Add photos"
              : `Add more photos`}
          </span>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <path d="M12 5v14M5 12h14" stroke="#322D28" strokeWidth="2" strokeLinecap="round"/>
          </svg>
        </div>

        {photos.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {photos.map((photo, index) => (
              <div
                key={index}
                className="relative w-20 h-20 rounded-[12px] overflow-hidden cursor-pointer group"
                onClick={() => setCropIndex(index)}
              >
                <img
                  src={photo.previewUrl}
                  alt={`Photo ${index + 1}`}
                  className="w-full h-full object-cover"
                />
                <div className={`absolute inset-0 flex items-center justify-center ${
                  photo.cropped ? 'bg-black/20' : 'bg-black/40'
                }`}>
                  {photo.cropped ? (
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className="text-white">
                      <path d="M20 6L9 17l-5-5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  ) : (
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className="text-white">
                      <path d="M6 2v6m0 8v6M2 6h6m8 0h6M18 12h4M6 12H2M12 2v4m0 12v4" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                    </svg>
                  )}
                </div>
                <button
                  className="absolute top-1 right-1 w-5 h-5 bg-black/60 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                  onClick={(e) => {
                    e.stopPropagation();
                    removePhoto(index);
                  }}
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" className="text-white">
                    <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                  </svg>
                </button>
              </div>
            ))}
          </div>
        )}

        {photos.length > 0 && (
          <p className="text-[#322D28] text-sm opacity-60">
            Tap a photo to adjust crop. {photos.filter(p => !p.cropped).length > 0 
              ? `${photos.filter(p => !p.cropped).length} photo(s) need cropping.` 
              : "All photos cropped ✓"}
          </p>
        )}
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          multiple
          className="hidden"
          onChange={handleFilesChange}
          disabled={created || loading}
        />

        {error && <p className="text-red-500 text-sm">{error}</p>}
        {progress && <p className="text-[#322D28] text-sm opacity-60">{progress}</p>}

        <div className="flex flex-col gap-3 mt-2">
          {!created ? (
            <>
              <button
                className="bg-beige-button rounded-[20px] py-4 text-[#322D28] disabled:opacity-40"
                onClick={handleSave}
                disabled={loading || !name.trim()}
              >
                {loading ? "Saving..." : "Save"}
              </button>
              <button
                className="py-4 text-[#322D28] opacity-50"
                onClick={onClose}
                disabled={loading}
              >
                Cancel
              </button>
            </>
          ) : (
            <>
              <button
                className="bg-beige-button rounded-[20px] py-4 text-[#322D28]"
                onClick={() => navigate(`/gallery/${encodeURIComponent(name.trim())}`)}
              >
                Open Gallery
              </button>
              <button
                className="py-4 text-[#322D28] opacity-50"
                onClick={onClose}
              >
                Close
              </button>
            </>
          )}
        </div>
      </div>

      {cropIndex !== null && photos[cropIndex] && (
        <CropModal
          imageUrl={photos[cropIndex].previewUrl}
          onConfirm={handleCropConfirm}
          onCancel={handleCropCancel}
        />
      )}
    </div>
  );
}

export default CreateGallery;
