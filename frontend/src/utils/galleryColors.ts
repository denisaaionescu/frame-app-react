// Culorile pentru galeriile - folosite în GalleryPage și FramePage
export const cardColors = [
  "#E4ECC9", // verde deschis
  "#FFF3E8", // bej
  "#F5E1F5", // mov deschis
  "#F5E1E1", // roz
  "#D4E5F7", // albastru deschis
  "#FCE4D6", // portocaliu deschis
];

// Culorile mai închise pentru butonul Add
export const cardColorsDark = [
  "#C8D4A9", // verde închis
  "#eeded0ff", // bej închis
  "#D9C5D9", // mov închis
  "#EDCDCD", // roz închis
  "#B8C9DB", // albastru închis
  "#E0C8BA", // portocaliu închis
];

export const defaultColor = "#F6EDE3";
export const defaultColorDark = "#D4C8BC";

// Ia culoarea pentru o galerie bazată pe index-ul ei în lista de galerii
export function getGalleryColor(galleryName: string, galleries: string[]): string {
  const index = galleries.indexOf(galleryName);
  if (index === -1) return defaultColor;
  return cardColors[index % cardColors.length];
}

// Ia culoarea închisă pentru butonul Add
export function getGalleryColorDark(galleryName: string, galleries: string[]): string {
  const index = galleries.indexOf(galleryName);
  if (index === -1) return defaultColorDark;
  return cardColorsDark[index % cardColorsDark.length];
}
