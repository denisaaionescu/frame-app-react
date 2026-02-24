import { useEffect, useState } from "react";
import Button from "../components/Button";
function FramePage() {
  const [galleries, setGalleries] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'frame' | 'gallery'>('frame');

  useEffect(() => {
    fetch("http://localhost:8000/api/galleries")
      .then((res) => res.json())
      .then((data) => setGalleries(data.galleries))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen px-4 py-8 flex flex-col items-center">
      <div className="flex items-center justify-between w-full">
        <div 
          className={`flex items-center justify-center px-[5px] py-[5px] cursor-pointer ${activeTab === 'frame' ? 'border-b-[2px] rounded-[15px] border-[#322D28]' : ''}`}
          onClick={() => setActiveTab('frame')}
        >
          <span className="text-[32px] text-black">Frame</span>
        </div>
        <div 
          className={`flex items-center justify-center px-[5px] py-[5px] cursor-pointer ${activeTab === 'gallery' ? 'border-b-[2px] rounded-[15px] border-[#322D28]' : ''}`}
          onClick={() => setActiveTab('gallery')}
        >
          <span className="text-[32px] text-black">Gallery</span>
        </div>
      </div>

      <div className="flex-1 w-full mt-8">
        {loading ? (
          <div className="flex justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-4 border-beige border-t-black"></div>
          </div>
        ) : galleries.length === 0 ? (
          <div className="flex flex-col items-center gap-4">
            <p className="text-black">No galleries added yet</p>
              <Button text="Create Gallery" color="#E4ECC9" path="/galleries/new" border="1px solid #322D28" />
          </div>
        ) : (
          <div>
            <h1 className="text-black text-xl">Galleries</h1>
            {galleries.map((gallery) => (
              <p key={gallery} className="text-black">{gallery}</p>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default FramePage;
