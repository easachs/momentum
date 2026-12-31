/**
 * Tailwind v3 config. Full reference: https://v3.tailwindcss.com/docs/configuration
 *
 * `content` lists the files Tailwind searches for class names. A class that appears in none of them is
 * left out of the compiled stylesheet, so a file missing from this list shows up as missing styles.
 */
module.exports = {
    content: [
        // Every app's templates: <app>/templates/**
        '../../*/templates/**/*.html',
        // Scripts that build markup
        '../../*/static/**/*.js',
        // Python files that contain class names
        '../../social/badges.py',
    ],
    plugins: [
        require('@tailwindcss/forms'), // sensible defaults for inputs
        require('@tailwindcss/typography'), // `prose`, used for AI insights
    ],
}
