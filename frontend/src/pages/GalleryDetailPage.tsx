import { useEffect, useState, useRef } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useBodyBackground } from "../hooks/useBodyBackground";
import { getGalleryColor, defaultColor } from "../utils/galleryColors";

interface Photo {
  filename: string;
  gallery: string;
  style: string;
  uploaded: string;
}

function GalleryDetailPage() {
  const { name } = useParams<{ name: string }>();
  const navigate = useNavigate();
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [galleries, setGalleries] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || !name) return;
    
    setUploading(true);
    
    for (const file of Array.from(files)) {
      const formData = new FormData();
      formData.append("file", file);
      
      try {
        await fetch(`/api/galleries/${encodeURIComponent(name)}/photos/upload`, {
          method: "POST",
          body: formData
        });
      } catch (err) {
        console.error("Failed to upload photo:", err);
      }
    }
    
    fetch(`/api/galleries/${encodeURIComponent(name)}/photos`)
      .then(res => res.json())
      .then(data => {
        const photoList = data?.photos ?? [];
        setPhotos(photoList.filter((p: Photo) => p.style === "original"));
      })
      .finally(() => setUploading(false));
    
    if (fileInputRef.current) fileInputRef.current.value = "";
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
          onChange={handleUpload}
          className="hidden"
        />
      </div>
      {loading ? (
        
        <div className="flex justify-center mt-12">
          <div className="animate-spin rounded-full h-8 w-8 border-4 border-beige border-t-[#322D28]" />
        </div>
      ) : photos.length === 0 ? (
        <p className="text-[#322D28] opacity-50 text-center mt-12">No photos yet</p>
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
          <div className="grid grid-cols-2 gap-3">
          {photos.map(photo => (
            <div key={photo.filename} className="flex flex-col gap-1">
              <img
                src={`/api/galleries/${encodeURIComponent(name!)}/photos/${encodeURIComponent(photo.filename)}?style=original`}
                alt={photo.filename}
                className="w-full aspect-square object-cover rounded-[16px]"
              />
            </div>
          ))}
        </div>
        </div>
      )}
    </div>
  );
}

export default GalleryDetailPage;
