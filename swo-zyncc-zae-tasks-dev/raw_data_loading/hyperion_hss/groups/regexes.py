# %%
GROUP_CONTENT = r'#group\n(?P<content>id,provider,name,description,internal_id\n(.+\n)+)'

GROUP_CHILDREN_CONTENT = r'(?P<header_block>\n{3}#group_children\n(?P<header>id,group_id,group_provider,user_id,user_provider\n))(?P<content>[\w\W]+)'
