from odoo import api,models,fields
from odoo.exceptions import ValidationError


class StockAccessRule(models.Model):

	_name = "stock.location"
	
	_inherit = "stock.location"

	accepted_users_ids = fields.Many2many('res.users', string='Accepted Users')

	@api.model
	def search(self, args, offset=0, limit=None, order=None):
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				args += [('accepted_users_ids', 'in', self.env.user.id)]
		return super().search(args, offset=offset, limit=limit, order=order)




class StockPickingTypeAccessRule(models.Model):

	_name = "stock.picking.type"
	
	_inherit = "stock.picking.type"

	accepted_users_ids = fields.Many2many('res.users', string='Accepted Users')


class StockWarehouseAccessRule(models.Model):

	_name = "stock.warehouse"
	
	_inherit = "stock.warehouse"

	accepted_users_ids = fields.Many2many('res.users', string='Accepted Users')
	

class StockPickingAccessRule(models.Model):

	_name = "stock.picking"
	
	_inherit = "stock.picking"

	@api.model
	def search(self, args, offset=0, limit=None, order=None):
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				args += ['|',
						 ('location_id.accepted_users_ids', 'in', self.env.user.id),
						 ('location_dest_id.accepted_users_ids', 'in', self.env.user.id)
						 ]
		return super().search(args, offset=offset, limit=limit, order=order)



class StockScrapAccessRule(models.Model):

	_name = "stock.scrap"
	
	_inherit = "stock.scrap"

	@api.model
	def search(self, args, offset=0, limit=None, order=None):
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				args += [('location_id.accepted_users_ids', 'in', self.env.user.id)]
		return super().search(args, offset=offset, limit=limit, order=order)



class StockQuantAccessRule(models.Model):

	_name = "stock.quant"
	
	_inherit = "stock.quant"

	@api.model
	def search(self, args, offset=0, limit=None, order=None):
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				args += [('location_id.accepted_users_ids', 'in', self.env.user.id)]
		return super().search(args, offset=offset, limit=limit, order=order)



class StockStockMoveAccessRule(models.Model):

	_name = "stock.move"
	
	_inherit = "stock.move"

	@api.model
	def search(self, args, offset=0, limit=None, order=None):
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				args += ['|',
						 ('location_id.accepted_users_ids', 'in', self.env.user.id),
						 ('location_dest_id.accepted_users_ids', 'in', self.env.user.id)
						 ]
		return super().search(args, offset=offset, limit=limit, order=order)

	@api.model
	def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None):
		"""
        Searches for records in the current model, applying access control based on user groups.

        Args:
            domain (list, optional): List of domain filters to apply (default: None).
            fields (list, optional): List of fields to retrieve (default: None).
            offset (int, optional): Offset from the beginning of the results (default: 0).
            limit (int, optional): Maximum number of records to return (default: None).
            order (str, optional): Order by clause (e.g., 'name ASC').

        Returns:
            list: List of dictionaries, where each dictionary represents a record and its fields.
        """

		# Access control logic (adapted for search_read)
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				domain = (domain or [], [
					'|',
					('location_id.accepted_users_ids', 'in', self.env.user.id),
					('location_dest_id.accepted_users_ids', 'in', self.env.user.id)
				])

		# Remove the 'count' argument (not used by search_read)
		# (Assuming it was a leftover from the Odoo 15 version)
		count = False  # Explicitly set count to False

		return super().search_read(domain=domain, fields=fields, offset=offset, limit=limit, order=order)

		
class StockStockMoveLineAccessRule(models.Model):

	_name = "stock.move.line"
	
	_inherit = "stock.move.line"

	@api.model
	def search(self, args, offset=0, limit=None, order=None):
		if not self.env.user.has_group('stocks_access_rules_custom.group_stock_location_admin'):
			if self.env.user.has_group('stocks_access_rules_custom.group_stock_location_user'):
				args += ['|',
						 ('location_id.accepted_users_ids', 'in', self.env.user.id),
						 ('location_dest_id.accepted_users_ids', 'in', self.env.user.id)
						 ]
		return super().search(args, offset=offset, limit=limit, order=order)


