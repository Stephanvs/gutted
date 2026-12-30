const screen = document.querySelector(".screen");
const motion = matchMedia(
  "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
);

function reset() {
  screen.classList.remove("active");
}

screen.addEventListener("pointermove", (event) => {
  if (!motion.matches || event.pointerType !== "mouse") return;
  const bounds = screen.getBoundingClientRect();
  const x = (event.clientX - bounds.left) / bounds.width;
  const y = (event.clientY - bounds.top) / bounds.height;
  screen.style.setProperty("--pitch", (0.5 - y) * 9 + "deg");
  screen.style.setProperty("--yaw", (x - 0.5) * 11 + "deg");
  screen.classList.add("active");
});

screen.addEventListener("pointerleave", reset);
screen.addEventListener("pointercancel", reset);
motion.addEventListener("change", reset);
window.addEventListener("blur", reset);
