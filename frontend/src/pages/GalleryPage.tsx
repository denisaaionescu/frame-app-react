

import Button from "../components/Button";
import TabNav from "../components/TabNav";
import { useBodyBackground } from "../hooks/useBodyBackground";

function GalleryPage() {
  useBodyBackground("var(--color-background-gallery)");

  return (
    <div className="min-h-screen w-full px-4 py-8 flex flex-col items-start bg-background-gallery gap-[20px] justify-start">
      <TabNav />
      <Button text="Create Gallery" color="var(--color-beige-button)" path="/galleries/new" />
    </div>
  );
}

export default GalleryPage;