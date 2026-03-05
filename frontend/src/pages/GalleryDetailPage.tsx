import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useBodyBackground } from "../hooks/useBodyBackground";

interface Photo {
  filename: string;
  gallery: string;
  style: string;
  uploaded: string;
}

function GalleryDetailPage() {
  useBodyBackground("var(--color-background-gallery)");
  const { name } = useParams<{ name: string }>();
  const navigate = useNavigate();
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!name) return;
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
    <div className="min-h-screen w-full px-4 py-8 flex flex-col bg-background-gallery gap-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate("/gallery")}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <path d="M15 19l-7-7 7-7" stroke="#322D28" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
        <h1 className="text-[22px] text-[#322D28]">{name}</h1>
      </div>
      {loading ? (
        <div className="flex justify-center mt-12">
          <div className="animate-spin rounded-full h-8 w-8 border-4 border-beige border-t-[#322D28]" />
        </div>
      ) : photos.length === 0 ? (
        <p className="text-[#322D28] opacity-50 text-center mt-12">No photos yet</p>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          {photos.map(photo => (
            <div key={photo.filename} className="flex flex-col gap-1">
              <img
                src={`/api/galleries/${encodeURIComponent(name!)}/photos/${encodeURIComponent(photo.filename)}?style=original`}
                alt={photo.filename}
                className="w-full aspect-square object-cover rounded-[16px]"
              />
              <p className="text-[#322D28] text-xs px-1 truncate">{photo.filename}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default GalleryDetailPage;
