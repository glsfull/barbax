<?php
/**
 * Barbax SEO events for ocStore 3.0.3.7 (no core files are modified).
 *
 * Registered in oc_event by deploy/sql/01_events.sql:
 *   catalog/view/common/header/before              -> extension/barbax/seo/header
 *   catalog/view/common/header/after               -> extension/barbax/seo/headerAfter
 *   catalog/view/information/contact/before        -> extension/barbax/seo/headingBefore
 *   catalog/view/product/special/before            -> extension/barbax/seo/headingBefore
 *   catalog/view/product/category/before           -> extension/barbax/seo/categoryBefore
 *   catalog/view/product/product/before            -> extension/barbax/seo/modulesBefore
 *   catalog/view/information/information/before    -> extension/barbax/seo/modulesBefore
 *   catalog/view/common/home/after                 -> extension/barbax/seo/home
 *   catalog/view/product/category/after            -> extension/barbax/seo/category
 *   catalog/view/product/product/after             -> extension/barbax/seo/product
 *   catalog/view/information/information/after     -> extension/barbax/seo/information
 *   catalog/view/information/contact/after         -> extension/barbax/seo/contact
 *   catalog/controller/extension/feed/google_sitemap/after -> extension/barbax/seo/sitemap
 *
 * What it does:
 *   - canonical: self-canonical on categories, brands, specials and information pages, including ?page=N
 *     (the theme prints no canonical there); sort/limit/filter variants point to the clean URL;
 *   - pagination: " — страница N" in <title>/description and the SEO text only on the first page;
 *   - noindex,follow on internal search results, compare and the one-brand manufacturer list;
 *   - Title/Description/H1 for pages without their own meta fields (contacts, specials) from the setting
 *     barbax_seo_route_meta (oc_setting, serialized JSON {"route": {"title":…, "description":…, "h1":…}});
 *   - live price: "Цена N ₽, <stock>." in product meta descriptions is refreshed from the product on every request;
 *   - meta template: products/categories with an empty meta_title or meta_description (cards added after this
 *     package) get "{name} Werkel {SKU} — купить в Barbax" and a description of up to 160 characters (metaTemplate()); hand-written meta from the package always wins;
 *   - one H1 per page: <h1> inside HTML modules of the layout positions becomes <div class="barbax-h1"> with the
 *     theme's h1 look (demoteH1(), H1_CSS);
 *   - alt = page H1 for images inside the category/information text that have no alt (4 found by the audit);
 *   - JSON-LD: Organization + WebSite/SearchAction + Store (LocalBusiness) on the home page, Store on contacts,
 *     ItemList on categories, FAQPage on every page whose description contains <div class="seo-faq">.
 *     Product/Offer/BreadcrumbList are already printed by the Unishop2 theme and are not duplicated;
 *   - sitemap.xml (stock google_sitemap feed): every product was listed once per category and once per brand
 *     (5 629 <url> for 1 233 addresses on 01.12.2026). Keeps the first entry of every address (the one with
 *     the image), drops non-SEO addresses (index.php?route=…, e.g. empty categories without a keyword) and the
 *     brand pages that .htaccess redirects to the home page, and adds the home page.
 *
 * Every handler returns null so the remaining event handlers keep running.
 * Debug: set BARBAX_SEO_DEBUG=1 in the environment (or define it) to write traces to the ocStore error log.
 */
class ControllerExtensionBarbaxSeo extends Controller {
	// Facts from https://barbax.ru/contacts (checked 01.12.2026). Keep in sync with the contacts page.
	const STREET = 'ул. Люблинская, д. 141';
	const CITY = 'Москва';
	const COUNTRY = 'RU';
	const HOURS = 'Mo-Fr 09:00-18:00';
	const PRICE_RANGE = '₽₽';
	// addresses answered with 301 by the barbax_seo .htaccess block (deploy_files.REDIRECTS: brand duplicates)
	const SITEMAP_EXCLUDE = array('/werkel', '/werkel-official');

	private function debug($message) {
		if (getenv('BARBAX_SEO_DEBUG') === '1' || (defined('BARBAX_SEO_DEBUG') && BARBAX_SEO_DEBUG)) {
			$this->log->write('[barbax_seo] ' . $message);
		}
	}

	private function page() {
		return isset($this->request->get['page']) ? max(1, (int)$this->request->get['page']) : 1;
	}

	private function base() {
		return rtrim($this->config->get('config_ssl') ? $this->config->get('config_ssl') : $this->config->get('config_url'), '/') . '/';
	}

	/** Canonical URL of the current page or '' when the page is left untouched (products keep the theme value). */
	private function canonical() {
		$route = $this->route();
		foreach (array_keys($this->request->get) as $key) {
			// OCFilter / filter pages are noindex and keep their own tags
			if (preg_match('/^(filter|ocf|ocfilter)/', $key)) {
				return '';
			}
		}
		$page = $this->page();
		$suffix = $page > 1 ? '&page=' . $page : '';

		switch ($route) {
			case 'common/home':
				return $this->url->link('common/home');
			case 'product/category':
				if (empty($this->request->get['path'])) {
					return '';
				}
				$parts = explode('_', (string)$this->request->get['path']);
				return $this->url->link('product/category', 'path=' . (int)end($parts) . $suffix);
			case 'product/manufacturer/info':
				if (empty($this->request->get['manufacturer_id'])) {
					return '';
				}
				return $this->url->link('product/manufacturer/info', 'manufacturer_id=' . (int)$this->request->get['manufacturer_id'] . $suffix);
			case 'product/special':
				return $this->url->link('product/special', ltrim($suffix, '&'));
			case 'information/information':
				if (empty($this->request->get['information_id'])) {
					return '';
				}
				return $this->url->link('information/information', 'information_id=' . (int)$this->request->get['information_id']);
			case 'information/contact':
				return $this->url->link('information/contact');
		}
		return '';
	}

	private function route() {
		return isset($this->request->get['route']) ? (string)$this->request->get['route'] : 'common/home';
	}

	/** Meta for the current route from the barbax_seo_route_meta setting (values are stored HTML-escaped). */
	private function routeMeta($field) {
		$meta = $this->config->get('barbax_seo_route_meta');
		if (is_string($meta)) {
			$meta = json_decode($meta, true);
		}
		$route = $this->route();
		return is_array($meta) && isset($meta[$route][$field]) && $meta[$route][$field] !== '' ? (string)$meta[$route][$field] : '';
	}

	/** Cuts $text to $max characters on a word boundary (no trailing punctuation). */
	public static function cut($text, $max) {
		$text = trim(preg_replace('/\s+/u', ' ', $text));
		if (mb_strlen($text, 'UTF-8') <= $max) {
			return $text;
		}
		$text = mb_substr($text, 0, $max + 1, 'UTF-8');
		$text = preg_replace('/\s+\S*$/u', '', $text);
		if (mb_strlen($text, 'UTF-8') > $max) {
			$text = mb_substr($text, 0, $max, 'UTF-8'); // one long word
		}
		return rtrim($text, " ,.;:—-");
	}

	/**
	 * Meta template for products and categories whose meta_title / meta_description are empty, e.g. cards
	 * added after the SEO package (deploy/sql/03_products.sql and 02_categories.sql fill all existing ones).
	 * $name is the plain-text name, $model the SKU (products only). Returns array(title, description).
	 */
	public static function metaTemplate($type, $name, $model = '') {
		$name = trim(preg_replace('/\s+/u', ' ', $name));
		$werkel = stripos($name, 'werkel') === false ? ' Werkel' : '';
		if ($type === 'product') {
			$sku = ($model !== '' && stripos($name, $model) === false) ? ' ' . $model : '';
			$title = $name . $werkel . $sku . ' — купить в Barbax';
			if (mb_strlen($title, 'UTF-8') > 70) {
				$title = self::cut($name . $werkel . $sku, 61) . ' | Barbax';
			}
			$desc = $name . $werkel . ($sku !== '' ? ' (артикул' . $sku . ')' : '') . ': цена, наличие, характеристики и фото. '
				. 'Доставка по всей России, самовывоз в Москве.';
		} else {
			$title = $name . $werkel . ' — купить, цены | Barbax';
			if (mb_strlen($title, 'UTF-8') > 70) {
				$title = self::cut($name . $werkel, 61) . ' | Barbax';
			}
			$desc = $name . $werkel . ' в интернет-магазине Barbax: цены, наличие, характеристики и фото. '
				. 'Доставка по всей России, самовывоз в Москве.';
		}
		return array($title, self::cut($desc, 160));
	}

	/** Fills empty meta of the current product/category page with metaTemplate() (values HTML-escaped like ocStore). */
	private function templateMeta(&$data) {
		$route = $this->route();
		$row = null;
		if ($route === 'product/product' && !empty($this->request->get['product_id'])) {
			$this->load->model('catalog/product');
			$row = $this->model_catalog_product->getProduct((int)$this->request->get['product_id']);
			$type = 'product';
		} elseif ($route === 'product/category' && !empty($this->request->get['path'])) {
			$parts = explode('_', (string)$this->request->get['path']);
			$this->load->model('catalog/category');
			$row = $this->model_catalog_category->getCategory((int)end($parts));
			$type = 'category';
		}
		if (!$row || empty($row['name'])) {
			return;
		}
		if ($type === 'product' && !empty($data['description'])) {
			$data['description'] = $this->livePrice($data['description'], $row);
		}
		$noTitle = trim(isset($row['meta_title']) ? $row['meta_title'] : '') === '';
		$noDesc = trim(isset($row['meta_description']) ? $row['meta_description'] : '') === '';
		if (!$noTitle && !$noDesc) {
			return;
		}
		$plain = html_entity_decode($row['name'], ENT_QUOTES, 'UTF-8');
		$model = $type === 'product' && isset($row['model']) ? html_entity_decode($row['model'], ENT_QUOTES, 'UTF-8') : '';
		list($title, $desc) = self::metaTemplate($type, $plain, $model);
		if ($noTitle) {
			$data['title'] = htmlspecialchars($title, ENT_COMPAT, 'UTF-8');
		}
		if ($noDesc) {
			$data['description'] = htmlspecialchars($desc, ENT_COMPAT, 'UTF-8');
		}
		$this->debug('meta template for ' . $route . ': ' . $title);
	}

	/**
	 * Product meta descriptions from the package say "Цена 5 675 ₽, в наличии." (values of the crawl on 01.12.2026).
	 * The phrase is rewritten on every request with the current price (special first, tax as on the product card) and
	 * stock, so the snippet never shows an outdated price. Other currencies than RUB or hidden prices: the phrase
	 * is removed instead of showing a wrong value.
	 */
	private function livePrice($description, $row) {
		$price = (float)(!empty($row['special']) ? $row['special'] : (isset($row['price']) ? $row['price'] : 0));
		if ($price > 0 && $this->config->get('config_tax') && isset($row['tax_class_id'])) {
			$price = $this->tax->calculate($price, $row['tax_class_id'], true);
		}
		$hidden = $this->config->get('config_customer_price') && !$this->customer->isLogged();
		$rub = in_array((string)$this->config->get('config_currency'), array('', 'RUB', 'RUR'), true);
		$status = isset($row['stock_status']) ? html_entity_decode($row['stock_status'], ENT_QUOTES, 'UTF-8') : '';
		$quantity = isset($row['quantity']) ? (int)$row['quantity'] : 0;
		return self::replacePrice($description, ($hidden || !$rub) ? 0 : $price, $quantity, $status);
	}

	/** "Цена N ₽, <stock>." -> current values (escaped like ocStore meta); price 0 removes the phrase. */
	public static function replacePrice($description, $price, $quantity, $status) {
		$rx = '/Цена [\d\x{00a0}\x{202f} ]+ ₽, [^.]*\.\s*/u';
		if (!preg_match($rx, $description)) {
			return $description;
		}
		if ($price <= 0) {
			return trim(preg_replace('/\s{2,}/u', ' ', preg_replace($rx, '', $description)));
		}
		$low = mb_strtolower($status, 'UTF-8');
		if ($quantity > 0 || mb_strpos($low, 'есть') !== false || (mb_strpos($low, 'налич') !== false && mb_strpos($low, 'нет') === false)) {
			$stock = 'в наличии';
		} else {
			$stock = $low !== '' ? $low : 'под заказ';
		}
		$phrase = 'Цена ' . number_format(round($price), 0, '', ' ') . ' ₽, ' . htmlspecialchars($stock, ENT_COMPAT, 'UTF-8') . '. ';
		return rtrim(preg_replace($rx, str_replace(array('\\', '$'), array('\\\\', '\\$'), $phrase), $description, 1));
	}

	/** view/common/header/before */
	public function header(&$route, &$data) {
		if ($this->routeMeta('title') !== '') {
			$data['title'] = $this->routeMeta('title');
		}
		if ($this->routeMeta('description') !== '') {
			$data['description'] = $this->routeMeta('description');
		}
		$this->templateMeta($data);

		$canonical = $this->canonical();
		if ($canonical !== '') {
			$links = array();
			foreach (isset($data['links']) ? $data['links'] : array() as $link) {
				if (!isset($link['rel']) || $link['rel'] !== 'canonical') {
					$links[] = $link;
				}
			}
			array_unshift($links, array('href' => $canonical, 'rel' => 'canonical'));
			$data['links'] = $links;
			$this->debug('canonical ' . $canonical);
		}

		$page = $this->page();
		if ($page > 1 && !empty($data['title']) && strpos($data['title'], 'страница ' . $page) === false) {
			$data['title'] .= ' — страница ' . $page;
			if (!empty($data['description'])) {
				$data['description'] = 'Страница ' . $page . '. ' . $data['description'];
			}
		}

		if (in_array($this->route(), array('product/search', 'product/compare', 'product/manufacturer'), true)) {
			$data['barbax_robots'] = 'noindex, follow';
		}
		return null;
	}

	/** view/common/header/after: robots meta for search results (no template change needed). */
	public function headerAfter(&$route, &$data, &$output) {
		if (!empty($data['barbax_robots']) && stripos($output, 'name="robots"') === false) {
			$output = $this->inject($output, '<meta name="robots" content="' . $data['barbax_robots'] . '" />');
		}
		return null;
	}

	/** view/information/contact/before, view/product/special/before: H1 from barbax_seo_route_meta. */
	public function headingBefore(&$route, &$data) {
		if ($this->routeMeta('h1') !== '') {
			$data['heading_title'] = $this->routeMeta('h1');
		}
		return null;
	}

	/** view/product/category/before: the SEO text is shown only on the first page of a category; one H1. */
	public function categoryBefore(&$route, &$data) {
		if ($this->page() > 1 && isset($data['description'])) {
			$data['description'] = '';
		}
		$this->demoteModules($data);
		return null;
	}

	/** view/product/product/before, view/information/information/before: one H1 per page. */
	public function modulesBefore(&$route, &$data) {
		$this->demoteModules($data);
		return null;
	}

	/**
	 * HTML modules placed in the layout columns (e.g. «розетки и выключатели h1», «Терморегуляторы низ») use <h1>
	 * for their own headings, so /ramki_werkel had 10 H1 and /termoregulyatory_werkel 22. The page heading of the
	 * template stays the only <h1>; module headings become <div class="barbax-h1"> styled like the theme's h1
	 * (H1_CSS, copied from the Unishop2 rules `h1 {font-size:1.8em; margin:0 0 25px; color:var(--h1-c)}` and the
	 * max-width 767px variant; Bootstrap's `.h1` is 36px/500 and would change the look).
	 */
	const H1_CSS = '.barbax-h1{display:block;font-size:1.8em;font-weight:700;margin:0 0 25px;color:var(--h1-c)}@media (max-width:767px){.barbax-h1{margin:0 0 20px;font-size:1.5em;line-height:1.3}}';

	private function demoteModules(&$data) {
		$style = false;
		foreach (array('column_left', 'column_right', 'content_top', 'content_bottom') as $key) {
			if (!empty($data[$key]) && is_string($data[$key]) && stripos($data[$key], '<h1') !== false) {
				$n = 0;
				$html = self::demoteH1($data[$key], $n);
				if ($n && !$style) {
					$html = '<style>' . self::H1_CSS . '</style>' . $html;
					$style = true;
				}
				$data[$key] = $html;
				$this->debug($n . ' module H1 demoted in ' . $key . ' of ' . $this->route());
			}
		}
	}

	/** <h1 attrs>…</h1> -> <div attrs class="barbax-h1 …">…</div>; $count gets the number of replaced headings. */
	public static function demoteH1($html, &$count = 0) {
		$count = 0;
		return preg_replace_callback('#<h1\b([^>]*)>(.*?)</h1\s*>#is', function ($m) use (&$count) {
			$count++;
			$attrs = $m[1];
			if (preg_match('#\bclass\s*=\s*(["\'])(.*?)\1#is', $attrs)) {
				$attrs = preg_replace('#\bclass\s*=\s*(["\'])(.*?)\1#is', 'class=${1}barbax-h1 ${2}${1}', $attrs, 1);
			} else {
				$attrs = ' class="barbax-h1"' . $attrs;
			}
			return '<div' . $attrs . '>' . $m[2] . '</div>';
		}, $html);
	}

	/** view/common/home/after */
	public function home(&$route, &$data, &$output) {
		$base = $this->base();
		$org = array(
			'@context' => 'https://schema.org',
			'@type' => 'Organization',
			'@id' => $base . '#organization',
			'name' => $this->config->get('config_name'),
			'url' => $base,
			'telephone' => $this->config->get('config_telephone'),
			'email' => $this->config->get('config_email'),
			'address' => $this->address(),
		);
		if ($this->config->get('config_logo')) {
			$org['logo'] = $base . 'image/' . $this->config->get('config_logo');
		}
		$site = array(
			'@context' => 'https://schema.org',
			'@type' => 'WebSite',
			'@id' => $base . '#website',
			'url' => $base,
			'name' => $this->config->get('config_name'),
			'inLanguage' => 'ru-RU',
			'publisher' => array('@id' => $base . '#organization'),
			'potentialAction' => array(
				'@type' => 'SearchAction',
				'target' => array(
					'@type' => 'EntryPoint',
					'urlTemplate' => $base . 'index.php?route=product/search&search={search_term_string}',
				),
				'query-input' => 'required name=search_term_string',
			),
		);
		$output = $this->inject($output, $this->ld($org) . $this->ld($site) . $this->ld($this->store()) . $this->faq($data, 'description'));
		return null;
	}

	/** view/information/contact/after */
	public function contact(&$route, &$data, &$output) {
		$output = $this->inject($output, $this->ld($this->store()));
		return null;
	}

	/** view/product/category/after */
	public function category(&$route, &$data, &$output) {
		$ld = '';
		if (!empty($data['products'])) {
			$limit = isset($this->request->get['limit']) ? (int)$this->request->get['limit'] : count($data['products']);
			$offset = ($this->page() - 1) * max(1, $limit);
			$items = array();
			foreach (array_values($data['products']) as $i => $product) {
				if (empty($product['href']) || empty($product['name'])) {
					continue;
				}
				$items[] = array('@type' => 'ListItem', 'position' => $offset + $i + 1,
				                 'url' => html_entity_decode($product['href'], ENT_QUOTES, 'UTF-8'),
				                 'name' => strip_tags(html_entity_decode($product['name'], ENT_QUOTES, 'UTF-8')));
			}
			if ($items) {
				$ld .= $this->ld(array('@context' => 'https://schema.org', '@type' => 'ItemList',
				                       'name' => isset($data['heading_title']) ? strip_tags(html_entity_decode($data['heading_title'], ENT_QUOTES, 'UTF-8')) : '',
				                       'numberOfItems' => count($items), 'itemListElement' => $items));
			}
		}
		if ($this->page() === 1) {
			$ld .= $this->faq($data, 'description');
		}
		$output = $this->inject($this->altInDescription($data, $output), $ld);
		return null;
	}

	/** view/product/product/after */
	public function product(&$route, &$data, &$output) {
		$output = $this->inject($output, $this->faq($data, 'description'));
		return null;
	}

	/** view/information/information/after */
	public function information(&$route, &$data, &$output) {
		$output = $this->inject($this->altInDescription($data, $output), $this->faq($data, 'description'));
		return null;
	}

	/**
	 * Images inside the page text that have no alt (or an empty one) get the page H1 as alt:
	 * the audit found 4 such images (two review articles, one category). Only the description fragment is
	 * changed, so header/footer images are not touched.
	 */
	private function altInDescription($data, $output) {
		if (!is_string($output) || empty($data['description']) || empty($data['heading_title'])) {
			return $output;
		}
		$desc = (string)$data['description'];
		$fixed = self::fillAlt($desc, strip_tags(html_entity_decode($data['heading_title'], ENT_QUOTES, 'UTF-8')));
		if ($fixed !== $desc && strpos($output, $desc) !== false) {
			$this->debug('alt added in description of ' . $this->route());
			$output = str_replace($desc, $fixed, $output);
		}
		return $output;
	}

	public static function fillAlt($html, $alt) {
		$n = 0;
		return preg_replace_callback('#<img\b([^>]*?)(\s*/?)>#iu', function ($m) use ($alt, &$n) {
			if (preg_match('#\balt\s*=\s*("[^"]*\S[^"]*"|\'[^\']*\S[^\']*\')#iu', $m[1])) {
				return $m[0];
			}
			$n++;
			$attrs = preg_replace('#\s*\balt\s*=\s*("\s*"|\'\s*\')#iu', '', $m[1]);
			$text = $n > 1 ? $alt . ' — фото ' . $n : $alt;
			return '<img' . $attrs . ' alt="' . htmlspecialchars($text, ENT_QUOTES, 'UTF-8') . '"' . $m[2] . '>';
		}, $html);
	}

	// ------------------------------------------------------------------ helpers

	/** controller/extension/feed/google_sitemap/after: one <url> per address, only indexable SEO URLs. */
	public function sitemap(&$route, &$args, &$output) {
		$xml = $this->response->getOutput();
		if (is_string($xml) && $xml !== '') {
			$this->response->setOutput(self::cleanSitemap($xml, $this->base()));
		}
	}

	public static function cleanSitemap($xml, $base) {
		if (!preg_match_all('#<url>.*?</url>#s', $xml, $m, PREG_OFFSET_CAPTURE) || !$m[0]) {
			return $xml;
		}
		$first = $m[0][0][1];
		$last = end($m[0]);
		$head = substr($xml, 0, $first);
		$tail = substr($xml, $last[1] + strlen($last[0]));
		$seen = array();
		$urls = array();
		$home = rtrim($base, '/') . '/';
		foreach ($m[0] as $u) {
			if (!preg_match('#<loc>\s*(.*?)\s*</loc>#s', $u[0], $l)) {
				continue;
			}
			$loc = html_entity_decode($l[1], ENT_QUOTES, 'UTF-8');
			$path = (string)parse_url($loc, PHP_URL_PATH);
			if (isset($seen[$loc]) || strpos($loc, '?') !== false || strpos($loc, 'index.php') !== false
			    || in_array(rtrim($path, '/'), self::SITEMAP_EXCLUDE, true)) {
				continue;
			}
			$seen[$loc] = true;
			$urls[] = $u[0];
		}
		if (!isset($seen[$home])) {
			array_unshift($urls, '<url>  <loc>' . htmlspecialchars($home, ENT_QUOTES, 'UTF-8') . '</loc>  <changefreq>daily</changefreq>  <priority>1.0</priority></url>');
		}
		return $head . implode('', $urls) . $tail;
	}

	private function address() {
		return array('@type' => 'PostalAddress', 'streetAddress' => self::STREET, 'addressLocality' => self::CITY,
		             'addressCountry' => self::COUNTRY);
	}

	private function store() {
		$base = $this->base();
		$store = array(
			'@context' => 'https://schema.org',
			'@type' => 'Store',
			'@id' => $base . '#store',
			'name' => $this->config->get('config_name'),
			'url' => $base,
			'telephone' => $this->config->get('config_telephone'),
			'email' => $this->config->get('config_email'),
			'address' => $this->address(),
			'openingHours' => self::HOURS,
			'priceRange' => self::PRICE_RANGE,
			'parentOrganization' => array('@id' => $base . '#organization'),
		);
		if ($this->config->get('config_logo')) {
			$store['image'] = $base . 'image/' . $this->config->get('config_logo');
		}
		return $store;
	}

	/**
	 * FAQPage from <div class="seo-faq"><h3>question</h3><p>answer</p>…</div> inside the page description.
	 * The questions are visible on the page, as Google and Yandex require for FAQ markup.
	 */
	public static function faqItems($html) {
		$html = html_entity_decode((string)$html, ENT_QUOTES, 'UTF-8');
		if (!preg_match('#<div[^>]*class="[^"]*seo-faq[^"]*"[^>]*>(.*?)</div>#su', $html, $block)) {
			return array();
		}
		preg_match_all('#<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|$)#su', $block[1], $m, PREG_SET_ORDER);
		$items = array();
		foreach ($m as $qa) {
			$q = trim(preg_replace('/\s+/u', ' ', strip_tags($qa[1])));
			$a = trim(preg_replace('/\s+/u', ' ', strip_tags($qa[2])));
			if ($q !== '' && $a !== '') {
				$items[] = array('@type' => 'Question', 'name' => $q,
				                 'acceptedAnswer' => array('@type' => 'Answer', 'text' => $a));
			}
		}
		return $items;
	}

	private function faq($data, $key) {
		$items = isset($data[$key]) ? self::faqItems($data[$key]) : array();
		if (!$items) {
			return '';
		}
		return $this->ld(array('@context' => 'https://schema.org', '@type' => 'FAQPage', 'mainEntity' => $items));
	}

	private function ld($obj) {
		$json = json_encode($obj, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
		// "</" must not appear inside a <script> element
		return '<script type="application/ld+json">' . str_replace('</', '<\/', $json) . '</script>' . "\n";
	}

	/** Inserts markup before </head> (falls back to the end of the document). */
	public static function inject($output, $markup) {
		if ($markup === '' || !is_string($output)) {
			return $output;
		}
		$pos = stripos($output, '</head>');
		return $pos === false ? $output . $markup : substr($output, 0, $pos) . $markup . substr($output, $pos);
	}
}
