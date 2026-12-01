<?php echo $header; ?><?php echo $column_left; ?>
<div id="content">
  <!-- ========== HEADER ========== -->
  <div class="page-header">
    <div class="container-fluid">
      <!-- USER TOOLS -->
      <div class="pull-right">
        <button type="button" class="btn btn-default" onClick="location.href = location.href.replace('/add' , '/cron').replace('/edit' , '/cron');" title="Back page"><i
                  class="fa fa-arrow-left"></i>
        </button>
      </div>
      <h1>ChatGPT SEO</h1>
      <!-- BREADCRUMBS -->
      <ul class="breadcrumb">
        <?php if(isset($breadcrumbs)) foreach($breadcrumbs as $bread) { ?> 
        <li><a href="<?php echo $bread['href']; ?>"><?php echo $bread['text']; ?></a></li>
        <?php } ?>
      </ul>
    </div>
  </div><!-- /header -->
  <!-- ========== CONTENT ========== -->
  <div class="container-fluid">
    <?php if ($error) { ?> 
    <div class="alert alert-danger">
      <i class="fa fa-info-circle"></i><?php echo $error; ?>
    </div>
    <?php } elseif ($success) { ?> 
    <div class="alert alert alert-success">
      <i class="fa fa-info-circle"></i><?php echo $success; ?>
    </div>
    <?php } ?>
    <div class="alert alert alert-success" hidden id="msg">
      <i class="fa fa-info-circle"></i> 
    </div> 
    <div class="panel panel-default">
      <div class="panel-heading">
	  <?php 
		if(!isset($chatgptseo_name)) $chatgptseo_name = '';
		if(!isset($chatgptseo_filter_category)) $chatgptseo_filter_category  = '';
		if(!isset($chatgptseo_filter_skip)) $chatgptseo_filter_skip  = '';
		if(!isset($chatgptseo_limit )) $chatgptseo_limit   = 0;
		if(!isset($chatgptseo_task_freeze )) $chatgptseo_task_freeze  = 0;
		if(!isset($chatgptseo_task_itemperiter )) $chatgptseo_task_itemperiter  = '';
		if(!isset($chatgptseo_task_status )) $chatgptseo_task_status = '';
		if(!isset($edit)) $edit = '';
	  
	  ;?>
        <h3 class="panel-title"><i class="fa fa-pencil"></i> <?php echo $title; ?> <?php echo $chatgptseo_name; ?></h3>
      </div>
      <div class="panel-body">
        <form method="post" enctype="multipart/form-data" id="form" class="form-horizontal">
			<div class="panel panel-default">
			  
			  <div class="row">
			   <div class="col-sm-12">
			    <div class="panel-body">
				  <div id="step1">
					<div class="form-group">
					  <label><?php echo $cron_project_name; ?>:</label>
					  <input type="text"  value="<?php echo isset($chatgptseo_name)?$chatgptseo_name:''; ?>" required placeholder="<?php echo $cron_project_name; ?>" name="chatgptseo_name" class="form-control" />
					</div>
					<div class="form-group">
					  <label><?php echo $cron_project_type; ?>:</label>
					  <?php if(!isset($chatgpt_seo_cron_type)) $chatgpt_seo_cron_type = '' ;?>
					  <select id="chatgpt_seo_cron_type" required name="chatgpt_seo_cron_type" class="form-control">
						<option value="" disabled <?php if (!$chatgpt_seo_cron_type) { ?> selected <?php } ?>>--- <?php echo $cron_project_type; ?> ---</option>
						<option <?php if ($chatgpt_seo_cron_type == 'product') { ?> selected <?php } ?> <?php if($edit && $chatgpt_seo_cron_type != 'product' ) {?> disabled <?php } ?> value="product"><?php echo $cron_project_product; ?></option>
						<option <?php if ($chatgpt_seo_cron_type == 'category') { ?> selected <?php } ?> <?php if($edit && $chatgpt_seo_cron_type != 'category' ) {?> disabled <?php } ?> value="category"><?php echo $cron_project_category; ?></option>
						<option <?php if ($chatgpt_seo_cron_type == 'manufacturer') { ?> selected <?php } ?> <?php if($edit && $chatgpt_seo_cron_type != 'manufacturer' ) {?> disabled <?php } ?> value="manufacturer"> <?php echo $cron_project_manufacturer; ?></option>
						<option <?php if ($chatgpt_seo_cron_type == 'review') { ?> selected <?php } ?> <?php if($edit && $chatgpt_seo_cron_type != 'review' ) {?> disabled <?php } ?> value="review"> <?php echo $cron_project_review; ?> </option>
					  </select>
					  
					</div>
				  </div>
				  
				  <div id="step2" class="hide">
				  
			
			<?php foreach($fields as $key => $value ) {?>
			<div id="<?php echo $key; ?>" class="hide">
				<h3>
				<?php echo $titles[$key]; ?> :
				<?php echo $cron_settings_field ; ?></h3>
				
				<?php if ($key != 'category') { ?>
				<div class="alert alert-info" role="alert">
				  <h4 class="alert-heading"><?php echo $cron_other_variable; ?></h4>
				  <?php if ($key == 'product') { ?><p> {attributes} {options} {price} {msn} {isbn} {sku} </p> <?php } ?>
				  <?php if ($key == 'manufacturer') { ?><p> {name} </p> <?php } ?>
				  <?php if ($key == 'review') { ?><p> {product_name} {product_description} </p> <?php } ?>
				</div>
				<?php } ?>
				
				<ul class="nav nav-tabs" id="language">
                <?php $index = 0; foreach ($languages as $language) { ?>
					<?php if($language['status'] && !( ($key == 'review') && ($index > 0) ) ) {?>
						<li <?php if ($index == 0) { ?>class="active"<?php } ?>><a href="#language<?php echo $language['language_id']; ?>" data-toggle="tab"><img src="language/<?php echo $language['code']; ?>/<?php echo $language['code']; ?>.png" title="<?php echo $language['name']; ?>" /> <?php echo $language['name']; ?></a></li>
					<?php $index++; } ?>
				<?php } ?>
				<li style="float:right;"><a href="javascript://" class="btn" data-toggle="tooltip" data-original-title="<?php echo $cron_autofill;?>" onclick="autoFill();"><i class="fa fa-pencil"></i></a></li>
              </ul>		
			  <div class="tab-content">
                <?php $index = 0; foreach ($languages as $language) { ?>
				<?php if($language['status'] && !( ($key == 'review') && ($index > 0) ) ) {?>
                <div class="tab-pane <?php if ($index == 0) { ?>active<?php } ?>" id="language<?php echo $language['language_id']; ?>">
                  <?php if(!isset($chatgptseo_fields)) { $chatgptseo_fields = []; $chatgptseo_fill = []; $chatgptseo_position  = []; $chatgptseo_quotes = []; }?>
				  <?php foreach ($value as $field) { ?>
					  <div class="form-group">
						<label class="col-sm-2 control-label"><?php echo $field['title']; ?></label>
						<div class="col-sm-8">
						  
						  <?php if(!isset($chatgptseo_fields[$language['language_id']][$field['name']])) $chatgptseo_fields[$language['language_id']][$field['name']] = ''; ?>
						  <?php if(!isset($chatgptseo_fill[$language['language_id']][$field['name']])) $chatgptseo_fill[$language['language_id']][$field['name']] = ''; ?>
						  <?php if(!isset($chatgptseo_position[$language['language_id']][$field['name']])) $chatgptseo_position[$language['language_id']][$field['name']] = ''; ?>
						  <?php if(!isset($chatgptseo_quotes[$language['language_id']][$field['name']])) $chatgptseo_quotes[$language['language_id']][$field['name']] = ''; ?>
						  <?php if ($field['type'] == 'textarea') { ?>
							<textarea <?php if ($field['name'] != 'name' && $chatgptseo_fill[$language['language_id']][$field['name']] != 'no') { ?> required <?php } ?> placeholder="<?php echo $cron_placheholder . $field['title']; ?>" rows="7" class="form-control" name="chatgptseo_fields[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]" ><?php echo $chatgptseo_fields[$language['language_id']][$field['name']]; ?></textarea>
						    <small class="form-text text-muted">
							<?php echo $cron_variable; ?> <b>"<?php echo '{'. $field['name'] . '}'; ?>"</b>
							</small>
						  <?php } ?>
						  
						  <?php if ($field['type'] == 'date') { ?>
							<input <?php if ($chatgptseo_fill[$language['language_id']][$field['name']] != 'no') { ?> required <?php } ?> placeholder="<?php echo $cron_placheholder . $field['title']; ?>" value="<?php echo $chatgptseo_fields[$language['language_id']][$field['name']]; ?>" class="form-control" type="date" name="chatgptseo_fields[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]" />
						  <?php } ?>
						  
						  <?php if ($field['type'] == 'checkbox') { ?>
							<select class="form-control" name="chatgptseo_fields[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]">
								<option <?php if ($chatgptseo_fields[$language['language_id']][$field['name']] == 1) { ?> selected <?php } ?> value="1"><?php echo $cron_yes; ?> </option>
								<option <?php if ($chatgptseo_fields[$language['language_id']][$field['name']] == 0) { ?> selected <?php } ?> value="0"><?php echo $cron_no; ?></option>
							</select>
						  <?php } ?>
						  
						  <?php if ($field['type'] == 'int') { ?>
							<input <?php if ($chatgptseo_fill[$language['language_id']][$field['name']] != 'no') { ?> required <?php } ?> placeholder="<?php echo $cron_placheholder . $field['title']; ?>" value="<?php echo $chatgptseo_fields[$language['language_id']][$field['name']]; ?>" class="form-control" type="number" step="1" min="1" max="5" name="chatgptseo_fields[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]" />
						  <?php } ?>
						  
						</div>
						<?php if ($key != 'review') { ?>
						<div class="col-sm-2">
							<div class="form-group">
							  <label><?php echo $cron_fill; ?></label>
							  
							  
							  <select onchange="checkField(this);" name="chatgptseo_fill[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]" class="form-control">
								<option <?php if($chatgptseo_fill[$language['language_id']][$field['name']] == 'no' ) {?> selected <?php } ?> value="no"><?php echo $cron_no; ?></option>
								<option <?php if( ((($field['name'] != 'name') and (!$chatgptseo_fill[$language['language_id']][$field['name']]) ) or ($chatgptseo_fill[$language['language_id']][$field['name']] == 'yes')  ) ) {?> selected <?php } ?> value="yes"><?php echo $cron_yes; ?></option>
								<option <?php if($chatgptseo_fill[$language['language_id']][$field['name']] == 'ifempty' ) {?> selected <?php } ?> value="ifempty"><?php echo $cron_ifempty; ?></option>
							  </select>
							</div>
							
							<div class="form-group">
							  <label><?php echo $cron_position; ?></label>
							  <select name="chatgptseo_position[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]" class="form-control">
								<option  value="replace" <?php if($chatgptseo_position[$language['language_id']][$field['name']] == 'replace' ) {?> selected <?php } ?>><?php echo $cron_replace; ?></option>
								<option value="concat" <?php if($chatgptseo_position[$language['language_id']][$field['name']] == 'concat' ) {?> selected <?php } ?>><?php echo $cron_concat; ?></option>
								<option value="concatb" <?php if($chatgptseo_position[$language['language_id']][$field['name']] == 'concatb' ) {?> selected <?php } ?>><?php echo $cron_concatb; ?></option>
							  </select>
							</div>
							
							<div class="form-group">
							  <label><?php echo $cron_strip_quotes; ?></label>
							  <select name="chatgptseo_quotes[<?php echo $language['language_id']; ?>][<?php echo $field['name']; ?>]" class="form-control">
								<option  value="0" <?php if($chatgptseo_quotes[$language['language_id']][$field['name']] == '0' ) {?> selected <?php } ?>><?php echo $cron_no; ?></option>
								<option value="1" <?php if($chatgptseo_quotes[$language['language_id']][$field['name']] == '1' ) {?> selected <?php } ?>><?php echo $cron_yes; ?></option>
							  </select>
							</div>
							
							
						</div>
						<?php } ?>
					  </div>
                  <?php } ?>
                </div>
				  <?php } ?>
                <?php  $index++; } ?>
              </div>
						
			</div>
			<?php } ?>  
				  </div>
				  <div class="hide" id="step3" >
					<?php foreach ($fields as $key => $value)  {?>
					<div id="filter_<?php echo $key; ?>" class="hide">
						
						<h3><?php echo $cron_filters; ?></h3>
						<div class="form-group">
							<label><?php echo $cron_filter_limit; ?>:</label>
							<input placeholder="<?php echo $cron_filter_limit; ?>" type="number" min="0" step="1" value="<?php if( ! $chatgptseo_limit) {?>0<?php }else{?><?php echo $chatgptseo_limit; ?><?php } ?>" class="form-control" name="chatgptseo_limit" />
							<small class="form-text text-muted">
								<?php echo $cron_filter_description; ?>
							</small>
						</div>
						<?php if ($key == 'product' || $key == 'review') { ?>
							<div class="form-group">
								<label><?php echo $cron_filter_category; ?>:</label>
								<select name="chatgptseo_filter_category" class="form-control">
									<option <?php if($chatgptseo_filter_category == 0) {?> selected <?php } ?> value="0"><?php echo $cron_all; ?> </option>
									<?php foreach($categories as $category ) {?>
										<option value="<?php echo $category['category_id']; ?>" <?php if($chatgptseo_filter_category == $category['category_id'] ) {?> selected <?php } ?> ><?php echo $category['name']; ?> </option>
									<?php } ?>
								</select>
							</div>
						<?php } ?>
						
						<?php if ($key != 'review') { ?>
						<div class="form-group">
								<label><?php echo $cron_almost_processed; ?>:</label>
								<select name="chatgptseo_filter_skip" class="form-control">
									<option <?php if($chatgptseo_filter_skip == 'over') {?> selected <?php } ?> value="0"><?php echo $cron_overrite; ?> </option>
									<option <?php if($chatgptseo_filter_skip == 'skip') {?> selected <?php } ?> value="1"><?php echo $cron_skip; ?> </option>
								</select>
						</div>
						<?php } ?>
						
					</div>
					<?php } ?>
					
				  
				  </div>
				  <div class="hide" id="step4">
					  <h1><?php echo $cron_preview; ?></h1>
					  <?php echo $cron_preview_empty; ?>
				  </div>
				  
				  <div class="hide" id="step5">
					<h1><?php echo $cron_task_gear; ?></h1>
					
					<div class="alert alert-primary" role="alert">
					  <p><?php echo $cron_warning_edit; ?></p>
					</div>
					
					<div class="form-group">
							<label><?php echo $cron_freeze; ?>:</label>
							<input placeholder="<?php echo $cron_task_freeze; ?>" type="number" min="0" step="1" value="<?php if(!$chatgptseo_task_freeze) {?>3500<?php }else{?><?php echo $chatgptseo_task_freeze; ?><?php } ?>" class="form-control" name="chatgptseo_task_freeze" />
					</div>
					
					<div class="form-group">
							<label><?php echo $cron_itemsperiteration; ?>:</label>
							<input placeholder="<?php echo $cron_itemsperiteration; ?>" type="number" min="1" step="1" max="5" value="<?php if(!$chatgptseo_task_itemperiter) {?>1<?php }else{?><?php echo $chatgptseo_task_itemperiter; ?><?php } ?>" class="form-control" name="chatgptseo_task_itemperiter" />
							<small class="form-text text-muted">
								<?php echo $cron_itemsperiteration_description; ?>
							</small>
					</div>
					
					<div class="form-group">
							<label><?php echo $cron_status; ?>:</label>
							<select name="chatgptseo_task_status" class="form-control">
									<option <?php if($chatgptseo_task_status == '1') {?> selected <?php } ?> value="1"><?php echo $cron_enabled; ?> </option>
									<option <?php if($chatgptseo_task_status == '0') {?> selected <?php } ?> value="0"><?php echo $cron_disabled; ?> </option>
							</select>
					</div>
					
					<?php if ($key != 'review') { ?>
					<div class="form-group">
							<label><?php echo $cron_task_lang; ?>:</label>
							<select name="chatgptseo_task_lang" class="form-control">
									<option <?php if($chatgptseo_task_lang == 0 ) {?> selected <?php } ?> value="0"><?php echo $cron_all; ?> </option>
									<?php foreach ($languages as $language) { ?>
										<?php if($language['status']) {?><option <?php if($chatgptseo_task_lang == $language['language_id'] ) {?> selected <?php } ?> value="<?php echo $language['language_id']; ?>"><?php echo $language['name']; ?> </option> <?php } ?>
									<?php } ?>
							</select>
					</div>
					<?php } ?>
					
					
					
					
				  </div>
				  
				  <button onclick="step.next();return false;" class="btn btn-success pull-right"><i class="fa fa-save"></i> <?php echo $cron_next; ?></button>
				  </div>
				  
			  </div>
			  
			  </div>
			</div>
        </form>
      </div>
    </div>
	
	<script>
	
	const changeType = (e) => {
	
		console.log(e);
	
	}
	
	function Navigator() {
		this.step = 1;
	}
	
	Navigator.prototype.next = function () {
		
		if(!this.checkform()){
			
			bootbox['alert']('<?php echo $cron_fields_error; ?>');
			return false;
		}
		if(this.step == 1 ){
			const type = $('#chatgpt_seo_cron_type').val();
			$('#' + type).removeClass("hide");
			$('#' + type).parent().find('.hide').remove();
		}
		
		if(this.step == 1+1 ){
			const type = $('#chatgpt_seo_cron_type').val();
			$('#filter_' + type).removeClass("hide");
			$('#filter_' + type).parent().find('.hide').remove();
		}
		
		if(this.step == $("#form .panel-body").children().length - 1 ){
			$('#form').submit();
			return false;
		}
		
		$('#step' + this.step).addClass('hide');
		this.step++;
		$('#step' + this.step).removeClass('hide');
		
		
		
	}
	
	Navigator.prototype.prev = function () {
		if(this.step == 1) return ;
		$('#step' + this.step).addClass('hide');
		this.step--;
		$('#step' + this.step).removeClass('hide');
	}
	
	Navigator.prototype.checkform = function () {
		
		const fields = $("#step" + this.step + " > div:not(.hide)" ).find('*[required]');
		let check = true;
		
		fields.each(function() {
		  if( !this.value ){
			check = false;
			return check;
		  }
		});
		
		return check;
	
	}
	
	const step = new Navigator();
	
	const checkField = (e) => {
		const field = $(e).parent().parent().prev().find('textarea,input:not("[type=hidden]")');
		console.log(field)
		e.value == 'no' ? field.removeAttr('required') : field.attr('required' , 'required');
	}
	
	$('#chatgpt_seo_cron_type').change(changeType);
	
	window.onload = () => {loadJsonEditor()};
	
	</script>
	<style>
	.panel-body {padding:5ex;} 
	</style>
	
  </div><!-- /content -->
</div>
<?php echo $footer; ?> 
