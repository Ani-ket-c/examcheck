/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{html,js,svelte,ts}'],
  theme: {
    extend: {
      colors: {
        exam: {
          red: '#3f7d75',      // Calm Paper primary accent
          darkred: '#31665f',
          lightred: '#e3efec',
          navy: '#26303a',
          paper: '#fdfcf8',
          ruled: '#d0e1f9'
        }
      }
    }
  },
  plugins: []
};
