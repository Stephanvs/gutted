const anatomy = document.querySelector(".anatomy");
if (anatomy) {
  const plate = anatomy.querySelector(".plate");
  const heart = new Image();
  heart.src = "/heart.webp";
  Promise.all([heart.decode(), import("./heart.js")])
    .then(([, { illuminate }]) => illuminate(plate, heart))
    .catch(() => {
      // The original engraving remains visible if WebGL cannot initialize.
    });
  const images = [
    ["heart", "Cor", "the heart"],
    ["lungs", "Pulmones", "the lungs"],
    ["chamber", "Ventriculus", "a heart cutaway"],
  ];
  let index = 0;
  anatomy.querySelectorAll("button").forEach(
    (button, i) =>
      (button.onclick = () => {
        index = (index + (i ? 1 : -1) + images.length) % images.length;
        const [file, label, description] = images[index];
        const img = plate.querySelector("img");
        img.src = "/" + file + ".webp";
        img.alt = "Anatomical engraving of " + description;
        anatomy.querySelector("figcaption span").textContent =
          "Fig. 0" + (index + 1) + "  /  " + label;
      }),
  );
  new IntersectionObserver(
    ([entry]) => {
      if (entry.intersectionRatio >= 0.3) plate.classList.add("loaded");
      plate.classList.toggle("visible", entry.isIntersecting);
    },
    { threshold: [0, 0.3] },
  ).observe(plate);
}
