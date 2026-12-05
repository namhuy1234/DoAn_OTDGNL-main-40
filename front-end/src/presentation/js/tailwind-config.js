// Cấu hình Tailwind dùng chung: màu chính xanh (brand), màu nhấn cam (accent) cho nút hành động, phông Open Sans.
tailwind.config = {
    theme: {
        extend: {
            fontFamily: { sans: ['"Open Sans"', 'ui-sans-serif', 'system-ui'] },
            colors: {
                brand: { 50: '#eef6ff', 100: '#dceaff', 200: '#bcd7fd', 300: '#8cbcfb', 500: '#2b7de9', 600: '#1668dc', 700: '#0f53b3', 800: '#0b3f8a' },
                accent: { 50: '#fff4ed', 100: '#ffe6d5', 200: '#ffcbaa', 300: '#fea574', 500: '#f26725', 600: '#e05716', 700: '#bd4711' }
            }
        }
    }
};
