const yellowTulips = '/yellow-tulips.webp';
const pinkTulips = '/pink-tulips.webp';
const purpleTulips = '/purple-tulips.webp';
import { useNavigate } from 'react-router-dom';
import { useBodyBackground } from './hooks/useBodyBackground';

function App() {
  const navigate = useNavigate();
  useBodyBackground('#FAEDCD');

  return (
    <div className="bg-beige min-h-screen px-4 py-8 flex flex-col items-center relative overflow-x-hidden">
      <div className="flex flex-col items-center justify-center gap-[18px]" >
        <p className="text-[34px] text-[#6E4C2D] text-center">HAPPIEST OF BIRTHDAYS!</p>
        <p className="text-[32px] text-[#6E4C2D] text-center">Love you so much!</p>
      </div>

      <div className="relative w-full flex-1 flex items-center justify-center overflow-hidden">

        <img
          src={yellowTulips}
          alt="Lalele Galbene"
          fetchPriority='high'
          className="absolute left-1/2 -translate-x-[71vw] top-[2vw] w-[107vw] z-10"
        />
        <img
          src={pinkTulips}
          alt="Lalele Roz"
          fetchPriority='high'
          className="absolute left-1/2 -translate-x-[26vw] top-[1vw] w-[107vw] z-10"
        />
        <img
          src={purpleTulips}
          alt="Lalele Mov"
          fetchPriority='high'
          className="absolute left-1/2 -translate-x-[51vw] top-[14vw] w-[99vw] z-20"
        />
      </div>
      <button className='absolute bottom-16 left-4 right-4 bg-[#E4ECC9] px-[20px] py-[20px] rounded-[40px] flex items-center justify-between border-[#6E4C2D] border-[1px] z-30' onClick={() => navigate('/frame')}>
        <span>Get Started</span>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M13 5L20 12L13 19M5 5L12 12L5 19" stroke="#111" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    </div>
  )
}
export default App;