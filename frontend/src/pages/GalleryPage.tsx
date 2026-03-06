import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Button from "../components/Button";
import TabNav from "../components/TabNav";
import { useBodyBackground } from "../hooks/useBodyBackground";
import CreateGallery from "./CreateGallery";
import Dots from "../assets/dots.png"
interface Photo {
  filename: string;
  gallery: string;
  style: string;
  uploaded: string;
}

interface GalleryWithPhotos {
  name: string;
  photos: Photo[];
}
const cardColors = [
  "#E4ECC9", 
  "#FFF3E8", 
  "#F5E1F5", 
  "#F5E1E1", 
  "#D4E5F7", 
  "#FCE4D6", 
];

function GalleryPage() {
  useBodyBackground("var(--color-background-gallery)");
  const navigate = useNavigate();
  const [showCreate, setShowCreate] = useState(false);
  const [galleries, setGalleries] = useState<GalleryWithPhotos[]>([]);
  const [loading, setLoading] = useState(true);
  const [openMenu, setOpenMenu] = useState<string | null>(null);

  const fetchData = async () => {
    try {
      const galleriesRes = await fetch("/api/galleries");
      const galleriesData = await galleriesRes.json();
      const galleryNames: string[] = galleriesData.galleries || [];

      const galleriesWithPhotos = await Promise.all(
        galleryNames.map(async (name) => {
          const photosRes = await fetch(`/api/galleries/${encodeURIComponent(name)}/photos`);
          const photosData = await photosRes.json();
          const photos = (photosData?.photos ?? []).filter((p: Photo) => p.style === "original");
          return { name, photos };
        })
      );

      setGalleries(galleriesWithPhotos);
    } catch (err) {
      console.error("Failed to fetch data:", err);
    } finally {
      setLoading(false);
    }
  };

  const selectGallery = async (galleryName: string) => {
    try {
      const settingsRes = await fetch("/api/settings");
      const settings = await settingsRes.json();
      
      await fetch("/api/settings/update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...settings,
          displayed_gallery: galleryName,
        }),
      });
      
      setOpenMenu(null);
      navigate("/frame");
    } catch (err) {
      console.error("Failed to select gallery:", err);
    }
  };

  const deleteGallery = async (galleryName: string) => {
    if (!confirm(`Are you sure you want to delete "${galleryName}"?`)) return;
    
    try {
      await fetch(`/api/galleries/${encodeURIComponent(galleryName)}/delete`, {
        method: "POST",
      });
      setOpenMenu(null);
      fetchData();
    } catch (err) {
      console.error("Failed to delete gallery:", err);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <div className="min-h-screen w-full px-4 py-8 flex flex-col items-start bg-background-gallery gap-2 justify-start relative">
      <TabNav />
      <Button text="Add Gallery" color="var(--color-beige-button)" onClick={() => setShowCreate(true)} />
      
      {loading ? (
        <div className="flex justify-center w-full mt-12">
          <div className="animate-spin rounded-full h-8 w-8 border-4 border-beige border-t-[#322D28]" />
        </div>
      ) : galleries.length === 0 ? (
        <p className="text-[#322D28] opacity-50 text-center w-full mt-8">No galleries yet</p>
      ) : (
        <div className="w-full relative mt-4 flex-col py-4" style={{ height: `${galleries.length * 200 + 60}px` }}>
          {galleries.map((gallery, index) => (
            <div 
              key={gallery.name} 
              className="absolute left-0 right-0 mx-auto flex flex-col gap-2 cursor-pointer w-[calc(100%-0px)] max-w-[372px] h-[210px] rounded-[15px] px-[9px] py-[23px]"
              style={{ top: `${index * 200}px`, zIndex: openMenu === gallery.name ? 100 : index, backgroundColor: cardColors[index % cardColors.length] }}
              onClick={() => navigate(`/gallery/${encodeURIComponent(gallery.name)}`)}
            >
              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between w-full">
                  <h2 className="text-[20px] text-[#322D28]">{gallery.name}</h2>
                  <div className="relative">
                    <img 
                      src={Dots} 
                      alt="dots" 
                      className="w-[21px] h-[21px] cursor-pointer"
                      onClick={(e) => {
                        e.stopPropagation();
                        setOpenMenu(openMenu === gallery.name ? null : gallery.name);
                      }}
                    />
                    {openMenu === gallery.name && (
                      <div className="absolute right-0 top-6 bg-white rounded-[12px] shadow-lg py-2 min-w-[150px] z-50">
                        <button
                          className="w-full px-4 py-2 text-left text-[#322D28] hover:bg-gray-100 text-sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            selectGallery(gallery.name);
                          }}
                        >
                          Select for Frame
                        </button>
                        <button
                          className="w-full px-4 py-2 text-left text-red-500 hover:bg-gray-100 text-sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            deleteGallery(gallery.name);
                          }}
                        >
                          Delete Gallery
                        </button>
                      </div>
                    )}
                  </div>
                </div>
                <p className="text-[#322D28] text-sm opacity-70">{gallery.photos.length} photos</p>

                {gallery.photos.length > 0 ? (
                  <div className="flex w-full gap-2 mt-2">
                    {gallery.photos.slice(0, 4).map((photo) => (
                      <img
                        key={photo.filename}
                        src={`/api/galleries/${encodeURIComponent(gallery.name)}/photos/${encodeURIComponent(photo.filename)}?style=original`}
                        alt={photo.filename}
                        className="max-w-20 w-full aspect-square object-cover rounded-[12px]"
                      />
                    ))}
                  </div>
                ) : (
                  <p className="text-[#322D28] opacity-50 text-sm">No photos yet</p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {showCreate && <CreateGallery onClose={() => { setShowCreate(false); fetchData(); }} />}
    </div>
  );
}

export default GalleryPage;