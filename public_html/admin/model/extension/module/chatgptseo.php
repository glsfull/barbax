<?php

class OpenEditor {
	
	private $db = null;
	private $config = null;
	private $cache = null;
	const THREADS = 3;
	
	function __construct(&$db , &$config , &$cache) {
		$this->db = $db;
		$this->config = $config;
		$this->cache = $cache;
	}
	
	public function editProduct(&$product_id, &$data)
    {

		foreach ($data['product_description'] as $language_id => $value) {
			
			$this->db->query("DELETE FROM `" . DB_PREFIX . "product_description` WHERE `language_id` = ".(int) $language_id." AND `product_id` = '" . (int)$product_id . "'");
			
			if(!$this->config->get("module_chatgptseo_br"))
				$value['description'] = nl2br($value['description']);
			
			$meta_h1 = isset($value['meta_h1']) ? "`meta_h1` = '" . $this->db->escape($value['meta_h1']) . "',":"";
			$short_description = isset($value['short_description']) ? "`short_description` = '" . $this->db->escape($value['short_description']) . "',":"";
			
			$sql = "INSERT INTO `" . DB_PREFIX . "product_description` SET `product_id` = '" . (int)$product_id . "', `language_id` = '" . (int)$language_id . "', ".$meta_h1. " " .$short_description . " `name` = '" . $this->db->escape($value['name']) . "', `description` = '" . $this->db->escape($value['description']) . "', `tag` = '" . $this->db->escape($value['tag']) . "', `meta_title` = '" . $this->db->escape($value['meta_title']) . "', `meta_description` = '" . $this->db->escape($value['meta_description']) . "', `meta_keyword` = '" . $this->db->escape($value['meta_keyword']) . "'";
			$this->db->query($sql);
		}
		
        $this->cache->delete("product");
    }
	
    public function editCategory(&$category_id, &$data)
    {
		foreach ($data['category_description'] as $language_id => $value) {
			
			$this->db->query("DELETE FROM `" . DB_PREFIX . "category_description` WHERE `language_id` = ".(int) $language_id." AND `category_id` = '" . (int)$category_id . "'");

			if(!$this->config->get("module_chatgptseo_br"))
				$value['description'] = nl2br($value['description']);
			$meta_h1 = isset($value['meta_h1']) ? "`meta_h1` = '" . $this->db->escape($value['meta_h1']) . "',":"";
			$short_description = isset($value['short_description']) ? "`short_description` = '" . $this->db->escape($value['short_description']) . "',":"";
			$this->db->query("INSERT INTO `" . DB_PREFIX . "category_description` SET `category_id` = '" . (int)$category_id . "', `language_id` = '" . (int)$language_id . "', ".$meta_h1.$short_description." `name` = '" . $this->db->escape($value['name']) . "', `description` = '" . $this->db->escape($value['description']) . "', `meta_title` = '" . $this->db->escape($value['meta_title']) . "', `meta_description` = '" . $this->db->escape($value['meta_description']) . "', `meta_keyword` = '" . $this->db->escape($value['meta_keyword']) . "'");
		}
    }
	
	public function editOcFilter(&$page_id , &$data){
		
		$this->db->query("DELETE FROM " . DB_PREFIX . "ocfilter_page_description WHERE page_id = '" . (int)$page_id . "'");
		
		
		
		foreach ($data['page_description'] as $language_id => $value) {
		   if(!$this->config->get("module_chatgptseo_br")){
				$value['description_top'] = nl2br($value['description_top']);
				$value['description_bottom'] = nl2br($value['description_bottom']);
		   }
			
		  $this->db->query("INSERT INTO " . DB_PREFIX . "ocfilter_page_description SET page_id = '" . (int)$page_id . "', language_id = '" . (int)$language_id . "', name = '" . $this->db->escape($value['name']) . "', heading_title = '" . $this->db->escape($value['heading_title']) . "', description_top = '" . $this->db->escape($value['description_top']) . "', description_bottom = '" . $this->db->escape($value['description_bottom']) . "', meta_title = '" . $this->db->escape($value['meta_title']) . "', meta_description = '" . $this->db->escape($value['meta_description']) . "', meta_keyword = '" . $this->db->escape($value['meta_keyword']) . "'");
		}
		
	}
	
	public function editManufacturer(&$manufacturer_id, &$data) {
		
		try {
			foreach ($data['manufacturer_description'] as $language_id => $value) {
				$name = isset($value['name']) ? "`name` = '" . $this->db->escape($value['name']) . "',":"";
				$this->db->query("DELETE FROM " . DB_PREFIX . "manufacturer_description WHERE manufacturer_id = '" . (int)$manufacturer_id . "' AND `language_id` = ".(int) $language_id."");
				if(!$this->config->get("module_chatgptseo_br"))
					$value['description'] = nl2br($value['description']);
				$this->db->query("INSERT INTO " . DB_PREFIX . "manufacturer_description SET manufacturer_id = '" . (int)$manufacturer_id . "', language_id = '" . (int)$language_id . "', ".$name." description = '" . $this->db->escape($value['description']) . "', meta_title = '" . $this->db->escape($value['meta_title']) . "', meta_h1 = '" . $this->db->escape($value['meta_h1']) . "', meta_description = '" . $this->db->escape($value['meta_description']) . "', meta_keyword = '" . $this->db->escape($value['meta_keyword']) . "'");
			}
		} catch(Exception $exc){
			$this->log->write('ChatGPT SEO '. json_encode($exc) );
			return false;
		}
		return true;
	}
}

chatgptdecoder(DIR_SYSTEM."library/chatgptseo/model.key");

?>