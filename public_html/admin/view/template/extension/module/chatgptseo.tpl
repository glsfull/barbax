<?php echo $header; ?><?php echo $column_left; ?>
<div id="content">
  <div class="page-header">
    <div class="container-fluid">
      <div class="pull-right">
        <button onclick="check()" data-toggle="tooltip" title="<?php echo $button_save; ?>" class="btn btn-primary"><i class="fa fa-save"></i></button>
        <a href="<?php echo $cancel; ?>" data-toggle="tooltip" title="<?php echo $button_cancel; ?>" class="btn btn-default"><i class="fa fa-reply"></i></a></div>
      <h1><?php echo $heading_title; ?></h1>
      <ul class="breadcrumb">
        <?php foreach ($breadcrumbs as $breadcrumb) { ?>
        <li><a href="<?php echo $breadcrumb['href']; ?>"><?php echo $breadcrumb['text']; ?></a></li>
        <?php } ?>
      </ul>
    </div>
  </div>
  <div class="container-fluid">
    <?php if ($error_warning) { ?>
    <div class="alert alert-danger alert-dismissible"><i class="fa fa-exclamation-circle"></i> <?php echo $error_warning; ?>
      <button type="button" class="close" data-dismiss="alert">&times;</button>
    </div>
    <?php } ?>
	<?php if ($success) { ?>
    <div class="alert alert-success alert-dismissible"><i class="fa fa-exclamation-circle"></i> <?php echo $success_license; ?>
      <button type="button" class="close" data-dismiss="alert">&times;</button>
    </div>
	<?php } else { ?>
	<div class="alert alert-danger alert-dismissible"><i class="fa fa-exclamation-circle"></i> <?php echo $error_license; ?>
      <button type="button" class="close" data-dismiss="alert">&times;</button>
    </div>
    <?php } ?>
    <div class="panel panel-default">
      <div class="panel-heading">
        <h3 class="panel-title"><i class="fa fa-pencil"></i> <?php echo $text_edit; ?></h3>
      </div>
      <div class="panel-body">
        <form action="<?php echo $action; ?>" method="post" enctype="multipart/form-data" id="form-module" class="form-horizontal">
		
		<div class="form-group">
            <label class="col-sm-2 control-label" for="input-license"><?php echo $entry_license; ?></label>
            <div class="col-sm-10">
              <input name="module_chatgptseo_key" required="required" id="input-license" class="form-control" value="<?php echo $module_chatgptseo_key; ?>">
            </div>
        </div>
		
		<div class="form-group">
            <label class="col-sm-2 control-label" for="input-status"><?php echo $entry_model; ?></label>
            <div class="col-sm-10">
              <select name="module_chatgptseo_model" id="input-model" class="form-control">
                <option value="text-davinci-003" <?php if ($module_chatgptseo_model == 'text-davinci-003') { ?> selected <?php } ?>>text-davinci-003</option>
                <option value="text-davinci-002" <?php if ($module_chatgptseo_model == 'text-davinci-002') { ?> selected <?php } ?>>text-davinci-002</option>
				<option value="gpt-3.5-turbo" <?php if ($module_chatgptseo_model == 'gpt-3.5-turbo') { ?> selected <?php } ?>>gpt-3.5-turbo</option>
				<option value="gpt-3.5-turbo-16k" <?php if ($module_chatgptseo_model == 'gpt-3.5-turbo-16k') { ?> selected <?php } ?>>gpt-3.5-turbo-16k</option>
				<option value="gpt-4" <?php if ($module_chatgptseo_model == 'gpt-4') { ?> selected <?php } ?>>gpt-4</option>
              </select>
            </div>
          </div>
		  

		
		<div class="form-group">
            <label class="col-sm-2 control-label" for="input-language"><?php echo $text_language; ?></label>
            
			<div class="col-sm-10">
              <select multiple name="module_chatgptseo_language[]" required="required"  class="form-control">
				  <?php foreach ($languages as $language) { ?>
					
					<?php if ( in_array($language['language_id'] , $module_chatgptseo_language )) { ?>
						<option selected="selected" value="<?php echo $language['language_id']; ?>"><?php echo $language['name']; ?></option>
					<?php } else { ?>
						<option value="<?php echo $language['language_id']; ?>"><?php echo $language['name']; ?></option>
					<?php } ?>
				  <?php } ?>
			  </select>
            </div>
          </div>
		
		   <div class="form-group">
            <label class="col-sm-2 control-label" for="input-tempe"><?php echo $text_temperature; ?> <span data-toggle="tooltip" data-original-title="<?php echo $text_temperature_desc; ?>"></span></label>
            <div class="col-sm-10">
              <input name="module_chatgptseo_temperature" type="number" min="0" max="1.99" step="0.01" id="input-tempe" class="form-control" required="required"  value="<?php echo $module_chatgptseo_temperature; ?>">
				<small class="form-text text-muted">
				<?php echo $text_temperature_short_desc; ?>
			  </small>
			</div>
          </div>
		  
		  <div class="form-group">
            <label class="col-sm-2 control-label" for="input-turbo"><?php echo $text_turbo_boost; ?> <span data-toggle="tooltip" data-original-title="<?php echo $text_turbo_boost_desc; ?>"></span> </label>
            <div class="col-sm-10">
              <input name="module_chatgptseo_turbo" type="number" min="1" max="10" step="1" id="input-turbo" class="form-control" required="required"  value="<?php echo $module_chatgptseo_turbo; ?>">
			   <small class="form-text text-muted">
				<?php echo $text_turbo_short_desc; ?>
			  </small>
			</div>
          </div>
		  
		   <div class="form-group">
            <label class="col-sm-2 control-label" for="input-tempe"><?php echo $text_freeze; ?></label>
            <div class="col-sm-10">
              <input name="module_chatgptseo_freeze" type="number" min="100" max="10000" step="50" id="input-freeze" class="form-control" required="required"  value="<?php echo $module_chatgptseo_freeze; ?>">
            </div>
          </div>
		  
		  <div class="form-group">
            <label class="col-sm-2 control-label" for="input-token"><?php echo $entry_token; ?></label>
            <div class="col-sm-10">
              <textarea name="module_chatgptseo_token" rows="5"  id="input-token" class="form-control" required="required"><?php echo $module_chatgptseo_token; ?></textarea>
			  <small class="form-text text-muted">
				<?php echo $text_token_more; ?>
			  </small></div>
          </div>
		  
		  <div class="form-group">
            <label class="col-sm-2 control-label" for="input-log"><?php echo $text_log; ?></label>
            <div class="col-sm-10">
              <select name="module_chatgptseo_log" id="input-log" class="form-control">
                <?php if ($module_chatgptseo_log) { ?>
                <option value="1" selected="selected"><?php echo $text_enabled; ?></option>
                <option value="0"><?php echo $text_disabled; ?></option>
                <?php } else { ?>
                <option value="1"><?php echo $text_enabled; ?></option>
                <option value="0" selected="selected"><?php echo $text_disabled; ?></option>
                <?php } ?>
              </select>
            </div>
          </div>
		  
		  <div class="form-group">
            <label class="col-sm-2 control-label"><?php echo $entry_br; ?></label>
            <div class="col-sm-10">
              <select name="module_chatgptseo_br" id="input-br-select" class="form-control">
                <?php if (!$module_chatgptseo_br) {?>
                <option value="0" selected="selected"><?php echo $text_enabled; ?></option>
                <option value="1"><?php echo $text_disabled; ?></option>
                <?php } else { ?>
                <option value="0"><?php echo $text_enabled; ?></option>
                <option value="1" selected="selected"><?php echo $text_disabled; ?></option>
                <?php } ?>
              </select>
            </div>
          </div>

		 <div class="form-group">
            <label class="col-sm-2 control-label" for="input-status"><?php echo $entry_status; ?></label>
            <div class="col-sm-10">
              <select name="module_chatgptseo_status" id="input-status" class="form-control">
                <?php if ($module_chatgptseo_status) { ?>
                <option value="1" selected="selected"><?php echo $text_enabled; ?></option>
                <option value="0"><?php echo $text_disabled; ?></option>
                <?php } else { ?>
                <option value="1"><?php echo $text_enabled; ?></option>
                <option value="0" selected="selected"><?php echo $text_disabled; ?></option>
                <?php } ?>
              </select>
            </div>
          </div>
		  
		  
		</form>
      </div>
    </div>
  </div>
  <style>
  span[data-toggle="tooltip"]:after {
    font-family: FontAwesome;
    color: #1E91CF;
    content: "\f059";
    margin-left: 4px;
  }
  </style>
  <script>
   function check(){
            if( isCorrect() )
				$("#form-module").submit();
			else
			{
				$('#form-module *[required]').each(function(){
					if( !this.value.trim() )
						$(this).parent().parent().addClass('has-error');
				})
			}
			return ;
    }
	
	function isCorrect(){
		let status = true;
		try{
			$('#form-module *[required]').each(function(){
				if( !this.value.trim() )
					status = false;
			})
		} catch(e){
			console.log(e);
		}
		return status;
	}
  </script>
<?php echo $footer; ?>