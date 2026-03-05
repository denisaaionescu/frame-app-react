import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

interface CreateGalleryProps {
  onClose: () => void;
}

function CreateGallery({ onClose }: CreateGalleryProps) {
  const [name, setName] = useState("");
  const [photos, setPhotos] = useState<File[]>([]);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState("");
  const [created, setCreated] = useState(false);
  const [error, setError] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  function handleFilesChange(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    setPhotos(prev => [...prev, ...files]);
    e.target.value = "";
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
        form.append("file", photos[i]);
        const uploadRes = await fetch(
          `/api/galleries/${encodeURIComponent(trimmed)}/photos/upload`,
          { method: "POST", body: form }
        );
        if (!uploadRes.ok) {
          const data = await uploadRes.json();
          setError(`Failed to upload ${photos[i].name}: ${data.detail ?? ""}`);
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
              : `${photos.length} photo${photos.length > 1 ? "s" : ""} selected`}
          </span>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <path d="M12 5v14M5 12h14" stroke="#322D28" strokeWidth="2" strokeLinecap="round"/>
          </svg>
        </div>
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
    </div>
  );
}

export default CreateGallery;
