<?php

namespace JPM\Toc\XF\BbCode\Renderer;

use JPM\Toc\BbCode\Toc;

class Html extends XFCP_Html
{
    public function filterFinalOutput($output)
    {
        $output = parent::filterFinalOutput($output);

        $output = preg_replace_callback(
            '/<!-- JPM_TOC_PLACEHOLDER_(\d+)_(\d+) -->/',
            function ($matches) {
                $maxDepth = (int)$matches[2];
                $headings = Toc::getHeadings();

                return Toc::buildTocHtml($headings, $maxDepth);
            },
            $output
        );

        Toc::resetHeadings();

        return $output;
    }
}
