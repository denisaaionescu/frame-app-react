import { useState, useCallback } from "react";
import Cropper from "react-easy-crop";
import type { Area } from "react-easy-crop";

export interface CropCoords {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

interface CropModalProps {
  imageUrl: string;
  onConfirm: (cropCoords: CropCoords) => void;
  onCancel: () => void;
}

const ASPECT_RATIO = 800 / 480;

function CropModal({ imageUrl, onConfirm, onCancel }: CropModalProps) {
  const [crop, setCrop] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [croppedAreaPixels, setCroppedAreaPixels] = useState<Area | null>(null);

  const onCropComplete = useCallback((_: Area, croppedPixels: Area) => {
    setCroppedAreaPixels(croppedPixels);
  }, []);

  function handleConfirm() {
    if (!croppedAreaPixels) return;
    
    onConfirm({
      left: Math.round(croppedAreaPixels.x),
      top: Math.round(croppedAreaPixels.y),
      right: Math.round(croppedAreaPixels.x + croppedAreaPixels.width),
      bottom: Math.round(croppedAreaPixels.y + croppedAreaPixels.height),
    });
  }

  return (
    <div className="fixed inset-0 bg-black z-[60] flex flex-col" onClick={e => e.stopPropagation()}>
      <div className="flex items-center justify-between px-4 py-4 bg-black/80">
        <button
          className="text-white/70 text-[16px]"
          onClick={onCancel}
        >
          Cancel
        </button>
        <span className="text-white text-[18px] font-medium">Crop Photo</span>
        <button
          className="text-white text-[16px] font-medium"
          onClick={handleConfirm}
        >
          Done
        </button>
      </div>

      <div className="flex-1 relative">
        <Cropper
          image={imageUrl}
          crop={crop}
          zoom={zoom}
          aspect={ASPECT_RATIO}
          onCropChange={setCrop}
          onZoomChange={setZoom}
          onCropComplete={onCropComplete}
          showGrid={true}
          style={{
            containerStyle: {
              background: "#000",
            },
          }}
        />
      </div>

      <div className="px-8 py-6 bg-black/80 flex items-center gap-4">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" className="text-white/60">
          <circle cx="11" cy="11" r="6" stroke="currentColor" strokeWidth="2"/>
          <path d="M8 11h6" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          <path d="M21 21l-4.35-4.35" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
        </svg>
        <input
          type="range"
          min={1}
          max={3}
          step={0.1}
          value={zoom}
          onChange={(e) => setZoom(Number(e.target.value))}
          className="flex-1 h-1 bg-white/30 rounded-full appearance-none cursor-pointer
            [&::-webkit-slider-thumb]:appearance-none
            [&::-webkit-slider-thumb]:w-5
            [&::-webkit-slider-thumb]:h-5
            [&::-webkit-slider-thumb]:bg-white
            [&::-webkit-slider-thumb]:rounded-full
            [&::-webkit-slider-thumb]:cursor-pointer"
        />
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" className="text-white/60">
          <circle cx="11" cy="11" r="6" stroke="currentColor" strokeWidth="2"/>
          <path d="M8 11h6" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          <path d="M11 8v6" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          <path d="M21 21l-4.35-4.35" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
        </svg>
      </div>
    </div>
  );
}

export default CropModal;
