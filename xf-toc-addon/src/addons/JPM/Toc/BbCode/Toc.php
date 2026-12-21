<?php

namespace JPM\Toc\BbCode;

use XF\BbCode\Renderer\AbstractRenderer;

class Toc
{
    protected static $headings = [];
    protected static $tocCount = 0;

    public static function resetHeadings()
    {
        self::$headings = [];
        self::$tocCount = 0;
    }

    public static function getHeadings(): array
    {
        return self::$headings;
    }

    public static function renderToc(
        $tagChildren,
        $tagOption,
        $tag,
        array $options,
        AbstractRenderer $renderer
    ): string {
        $tocId = ++self::$tocCount;

        $maxDepth = 6;
        if (is_string($tagOption) && $tagOption !== '')
        {
            $parsed = self::parseOption($tagOption);
            if (isset($parsed['depth']))
            {
                $maxDepth = max(1, min(6, (int)$parsed['depth']));
            }
        }

        return "<!-- JPM_TOC_PLACEHOLDER_{$tocId}_{$maxDepth} -->";
    }

    public static function renderHeading(
        $tagChildren,
        $tagOption,
        $tag,
        array $options,
        AbstractRenderer $renderer,
        int $level
    ): string {
        $text = $renderer->renderSubTreePlain($tagChildren);
        $text = trim($text);

        if ($text === '')
        {
            return '';
        }

        $slug = self::slugify($text);
        $uniqueId = $slug . '-' . count(self::$headings);

        self::$headings[] = [
            'level' => $level,
            'text' => $text,
            'id' => $uniqueId,
        ];

        $renderedContent = $renderer->renderSubTree($tagChildren, $options);
        $escapedId = htmlspecialchars($uniqueId, ENT_QUOTES, 'UTF-8');

        return '<span class="u-anchorTarget" id="' . $escapedId . '"></span>'
            . '<h' . $level . ' class="jpmToc-heading">'
            . '<a href="#' . $escapedId . '" class="jpmToc-headingLink">' . $renderedContent . '</a>'
            . '</h' . $level . '>';
    }

    public static function renderH1($tagChildren, $tagOption, $tag, array $options, AbstractRenderer $renderer): string
    {
        return self::renderHeading($tagChildren, $tagOption, $tag, $options, $renderer, 1);
    }

    public static function renderH2($tagChildren, $tagOption, $tag, array $options, AbstractRenderer $renderer): string
    {
        return self::renderHeading($tagChildren, $tagOption, $tag, $options, $renderer, 2);
    }

    public static function renderH3($tagChildren, $tagOption, $tag, array $options, AbstractRenderer $renderer): string
    {
        return self::renderHeading($tagChildren, $tagOption, $tag, $options, $renderer, 3);
    }

    public static function renderH4($tagChildren, $tagOption, $tag, array $options, AbstractRenderer $renderer): string
    {
        return self::renderHeading($tagChildren, $tagOption, $tag, $options, $renderer, 4);
    }

    public static function renderH5($tagChildren, $tagOption, $tag, array $options, AbstractRenderer $renderer): string
    {
        return self::renderHeading($tagChildren, $tagOption, $tag, $options, $renderer, 5);
    }

    public static function renderH6($tagChildren, $tagOption, $tag, array $options, AbstractRenderer $renderer): string
    {
        return self::renderHeading($tagChildren, $tagOption, $tag, $options, $renderer, 6);
    }

    public static function buildTocHtml(array $headings, int $maxDepth = 6): string
    {
        $filtered = array_filter($headings, function ($h) use ($maxDepth) {
            return $h['level'] <= $maxDepth;
        });

        if (count($filtered) < 2)
        {
            return '';
        }

        $html = '<div class="jpmToc">';
        $html .= '<div class="jpmToc-title">Table of Contents</div>';
        $html .= '<nav class="jpmToc-nav"><ol class="jpmToc-list">';

        $minLevel = min(array_column($filtered, 'level'));

        foreach ($filtered as $heading)
        {
            $depth = $heading['level'] - $minLevel;
            $escapedId = htmlspecialchars($heading['id'], ENT_QUOTES, 'UTF-8');
            $escapedText = htmlspecialchars($heading['text'], ENT_QUOTES, 'UTF-8');

            $html .= '<li class="jpmToc-item jpmToc-item--depth' . $depth . '">';
            $html .= '<a href="#' . $escapedId . '" class="jpmToc-link">' . $escapedText . '</a>';
            $html .= '</li>';
        }

        $html .= '</ol></nav></div>';

        return $html;
    }

    protected static function slugify(string $text): string
    {
        $slug = strtolower($text);
        $slug = preg_replace('/[^a-z0-9\s-]/', '', $slug);
        $slug = preg_replace('/[\s-]+/', '-', $slug);
        $slug = trim($slug, '-');

        if ($slug === '')
        {
            $slug = 'heading';
        }

        return $slug;
    }

    protected static function parseOption(string $option): array
    {
        $result = [];
        $parts = preg_split('/\s+/', trim($option));

        foreach ($parts as $part)
        {
            if (strpos($part, '=') !== false)
            {
                [$key, $value] = explode('=', $part, 2);
                $result[strtolower(trim($key))] = trim($value);
            }
        }

        return $result;
    }
}
