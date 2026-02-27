import { useNavigate } from 'react-router-dom';

interface ButtonProps {
  text: string;
  color: string;
  path: string;
  border?: string; // optional, ex: "2px solid #322D28"
}

function Button({ text, color, path, border }: ButtonProps) {
  const navigate = useNavigate();

  return (
    <div
      className="px-6 py-3 rounded-[20px] text-black flex items-center justify-center" 
      style={{ backgroundColor: color, border: border }}
      onClick={() => navigate(path)}
    >
      <p className="text-black">{text}</p>
    </div>
  );
}

export default Button;