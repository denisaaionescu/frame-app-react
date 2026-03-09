import { useEffect, useState, useRef } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useBodyBackground } from "../hooks/useBodyBackground";
import { getGalleryColor, defaultColor } from "../utils/galleryColors";
import CropModal, { type CropCoords } from "../components/CropModal";

interface Photo {
  filename: string;
  gallery: string;
  style: string;
  uploaded: string;
}

interface PendingPhoto {
  file: File;
  previewUrl: string;
  cropCoords?: CropCoords;
}

function GalleryDetailPage() {
  const { name } = useParams<{ name: string }>();
  const navigate = useNavigate();
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [galleries, setGalleries] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedPhoto, setSelectedPhoto] = useState<Photo | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const [pendingPhotos, setPendingPhotos] = useState<PendingPhoto[]>([]);
  const [cropIndex, setCropIndex] = useState<number | null>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || !name) return;
    
    const newPending: PendingPhoto[] = Array.from(files).map(file => ({
      file,
      previewUrl: URL.createObjectURL(file),
    }));
    
    setPendingPhotos(newPending);
    setCropIndex(0);
    
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleCropConfirm = async (coords: CropCoords) => {
    if (cropIndex === null) return;
    
    const updatedPending = [...pendingPhotos];
    updatedPending[cropIndex] = { ...updatedPending[cropIndex], cropCoords: coords };
    setPendingPhotos(updatedPending);
    
    if (cropIndex < pendingPhotos.length - 1) {
      setCropIndex(cropIndex + 1);
    } else {
      setCropIndex(null);
      await uploadPhotos(updatedPending);
    }
  };

  const handleCropCancel = async () => {
    if (cropIndex === null) return;
    
    if (cropIndex < pendingPhotos.length - 1) {
      setCropIndex(cropIndex + 1);
    } else {
      setCropIndex(null);
      await uploadPhotos(pendingPhotos);
    }
  };

  const uploadPhotos = async (photosToUpload: PendingPhoto[]) => {
    if (!name) return;
    
    setUploading(true);
    
    for (const photo of photosToUpload) {
      const formData = new FormData();
      formData.append("file", photo.file);
      
      let url = `/api/galleries/${encodeURIComponent(name)}/photos/upload`;
      if (photo.cropCoords) {
        const params = new URLSearchParams({
          crop_left: String(photo.cropCoords.left),
          crop_top: String(photo.cropCoords.top),
          crop_right: String(photo.cropCoords.right),
          crop_bottom: String(photo.cropCoords.bottom),
        });
        url += `?${params}`;
      }
      
      try {
        await fetch(url, {
          method: "POST",
          body: formData
        });
      } catch (err) {
        console.error("Failed to upload photo:", err);
      }
      
      URL.revokeObjectURL(photo.previewUrl);
    }
    
    setPendingPhotos([]);
    
    fetch(`/api/galleries/${encodeURIComponent(name)}/photos`)
      .then(res => res.json())
      .then(data => {
        const photoList = data?.photos ?? [];
        setPhotos(photoList.filter((p: Photo) => p.style === "original"));
      })
      .finally(() => setUploading(false));
  };

  const handleDelete = async (photo: Photo) => {
    if (!name) return;
    
    try {
      const res = await fetch(`/api/galleries/${encodeURIComponent(name)}/photos/${encodeURIComponent(photo.filename)}/delete`, {
        method: "POST"
      });
      
      if (res.ok) {
        setPhotos(photos.filter(p => p.filename !== photo.filename));
        setSelectedPhoto(null);
      } else {
        console.error("Failed to delete photo");
      }
    } catch (err) {
      console.error("Failed to delete photo:", err);
    }
  };

  const bgColor = name ? getGalleryColor(name, galleries) : defaultColor;
  useBodyBackground(bgColor);

  useEffect(() => {
    if (!name) return;
    
    setLoading(true);
    setPhotos([]);
    
    fetch("/api/galleries")
      .then(res => res.json())
      .then(data => {
        setGalleries(data?.galleries ?? []);
      });

    fetch(`/api/galleries/${encodeURIComponent(name)}/photos`)
      .then(res => res.json())
      .then(data => {
        const photoList = data?.photos ?? [];
        setPhotos(photoList.filter((p: Photo) => p.style === "original"));
      })
      .catch(err => console.error("Failed to fetch photos:", err))
      .finally(() => setLoading(false));
  }, [name]);

  return (
    <div className="min-h-screen w-full px-4 py-8 flex flex-col gap-6" style={{ backgroundColor: bgColor }}>
      <div className="flex items-center justify-between">
        <button onClick={() => navigate("/gallery")}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <path d="M15 19l-7-7 7-7" stroke="#322D28" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
        
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          multiple
          onChange={handleFileSelect}
          className="hidden"
        />
      </div>
      {loading ? (
        
        <div className="flex justify-center mt-12">
          <div className="animate-spin rounded-full h-8 w-8 border-4 border-beige border-t-[#322D28]" />
        </div>
      ) : (
        <div className="flex flex-col gap-6 ">
          <div className="flex justify-between items-center w-full ">
          <h1 className="text-[22px] text-[#322D28]">{name}</h1>
          <button 
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          className="flex items-center gap-2 rounded-[15px] text-sm"
        >
          {uploading ? (
            <div className="animate-spin rounded-[15px] h-4 w-4 border-2 border-white border-t-transparent" />
          ) : (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="black" strokeWidth="2" strokeLinecap="round"/>
            </svg>
          )}
          Add Photos
        </button>
        </div>
        
        {photos.length === 0 ? (
          <p className="text-[#322D28] opacity-50 text-center mt-12">No photos yet</p>
        ) : (
          <div className="grid grid-cols-2 gap-3">
          {photos.map(photo => (
            <div 
              key={photo.filename} 
              className="flex flex-col gap-1 cursor-pointer"
              onClick={() => setSelectedPhoto(photo)}
            >
              <img
                src={`/api/galleries/${encodeURIComponent(name!)}/photos/${encodeURIComponent(photo.filename)}?style=original`}
                alt={photo.filename}
                className="w-full aspect-square object-cover rounded-[16px]"
              />
            </div>
          ))}
        </div>
        )}
        </div>
      )}
      {selectedPhoto && (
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
              src={`/api/galleries/${encodeURIComponent(name!)}/photos/${encodeURIComponent(selectedPhoto.filename)}?style=original`}
              alt={selectedPhoto.filename}
              className="w-full rounded-[20px] object-contain max-h-[70vh]"
            />
            <button 
              onClick={() => handleDelete(selectedPhoto)}
              className="absolute -bottom-14 left-1/2 -translate-x-1/2 bg-red-500 text-white p-3 rounded-full"
            >
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m3 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6h14zM10 11v6M14 11v6" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </button>
          </div>
        </div>
      )}

      {cropIndex !== null && pendingPhotos[cropIndex] && (
        <CropModal
          imageUrl={pendingPhotos[cropIndex].previewUrl}
          onConfirm={handleCropConfirm}
          onCancel={handleCropCancel}
        />
      )}
    </div>
  );
}

export default GalleryDetailPage;
