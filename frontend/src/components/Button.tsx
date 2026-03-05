import { useNavigate } from 'react-router-dom';

interface ButtonProps {
  text: string;
  color: string;
  path?: string;
  border?: string;
  onClick?: () => void;
}

function Button({ text, color, path, border, onClick }: ButtonProps) {
  const navigate = useNavigate();

  function handleClick() {
    if (onClick) onClick();
    else if (path) navigate(path);
  }

  return (
    <div
      className="px-6 py-3 rounded-[20px] text-black flex items-center justify-center"
      style={{ backgroundColor: color, border: border }}
      onClick={handleClick}
    >
      <p className="text-black">{text}</p>
    </div>
  );
}

export default Button;