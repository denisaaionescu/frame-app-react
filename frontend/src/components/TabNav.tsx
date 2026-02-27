import { useNavigate, useLocation } from 'react-router-dom';

function TabNav() {
  const navigate = useNavigate();
  const location = useLocation();
  
  const isFrame = location.pathname === '/frame';
  const isGallery = location.pathname === '/gallery';

  return (
    <div className="flex items-center justify-between w-full">
      <div 
        className={`flex items-center justify-center px-[5px] py-[5px] cursor-pointer ${isFrame ? 'border-b-[2px] rounded-[15px] border-[#322D28]' : ''}`}
        onClick={() => navigate('/frame')}
      >
        <span className="text-[32px] text-black">Frame</span>
      </div>
      <div 
        className={`flex items-center justify-center px-[5px] py-[5px] cursor-pointer ${isGallery ? 'border-b-[2px] rounded-[15px] border-[#322D28]' : ''}`}
        onClick={() => navigate('/gallery')}
      >
        <span className="text-[32px] text-black">Gallery</span>
      </div>
    </div>
  );
}

export default TabNav;
