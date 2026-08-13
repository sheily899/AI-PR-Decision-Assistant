# Focus Quality Evidence Export

Date: 2026-08-13

This export shows the raw evidence behind the 30 owner-calibration Focus samples. It is a read-only trace dump: the goal is to make manual review easy, not to add new judgments.

## FQ-001 - business / case-001 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: permission_consistency, model_rename, data_integrity
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
When a Django model is renamed, the related default permission codenames and human-readable names must be renamed consistently so they do not retain the old model identity.
```

Focus claim / reviewer question:

```text
When a Django model is renamed, the related default permission codenames and human-readable names are renamed consistently so they do not retain the old model identity.
Does the code in EV-HUNK-004 correctly implement the renaming of default permission codenames and human-readable names for the renamed model, as required by EV-REQ-INPUT?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-004` django/contrib/auth/management/__init__.py:110-193
```diff
@@ -108,6 +110,84 @@ def create_permissions(
             print("Adding permission '%s'" % perm)
 
 
+class RenamePermission(migrations.RunPython):
+    def __init__(self, app_label, old_model, new_model):
+        self.app_label = app_label
+        self.old_model = old_model
+        self.new_model = new_model
+        super(RenamePermission, self).__init__(
+            self.rename_forward, self.rename_backward
+        )
+
+    def _rename(self, apps, schema_editor, old_model, new_model):
+        ContentType = apps.get_model("contenttypes", "ContentType")
+        # Use the live Permission model instead of the frozen one, since frozen
+        # models do not retain foreign key constraints.
+        from django.contrib.auth.models import Permission
+
+        db = schema_editor.connection.alias
+        ctypes = ContentType.objects.filter(
+            app_label=self.app_label, model__icontains=old_model.lower()
+        )
+        for permission in Permission.objects.filter(
+            content_type_id__in=ctypes.values("id")
+        ):
+            prefix = permission.codename.split("_")[0]
+            default_verbose_name = camel_case_to_spaces(new_model)
+
+            new_codename = f"{prefix}_{new_model.lower()}"
+            new_name = f"Can {prefix} {default_verbose_name}"
+
+            if permission.codename != new_codename or permission.name != new_name:
+                permission.codename = new_codename
+                permission.name = new_name
+                try:
+                    with transaction.atomic(using=db):
+                        permission.save(update_fields={"name", "codename"})
+                except IntegrityError:
+                    pass
+
+    def rename_forward(self, apps, schema_editor):
+        self._rename(apps, schema_editor, self.old_model, self.new_model)
+
+    def rename_backward(self, apps, schema_editor):
+        self._rename(apps, schema_editor, self.new_model, self.old_model)
+
+
+def rename_permissions(
+    plan,
+    verbosity=2,
+    interactive=True,
+    using=DEFAULT_DB_ALIAS,
+    apps=global_apps,
+    **kwargs,
+):
+    """
+    Insert a `RenamePermissionType` operation after every planned `RenameModel`
+    operation.
+    """
+    try:
+        Permission = apps.get_model("auth", "Permission")
+    except LookupError:
+        return
+    else:
+        if not router.allow_migrate_model(using, Permission):
+            return
+
+    for migration, backward in plan:
+        inserts = []
+        for index, operation in enumerate(migration.operations):
+            if isinstance(operation, migrations.RenameModel):
+                operation = RenamePermission(
+                    migration.app_label,
+                    operation.old_name,
+                    operation.new_name,
+                )
+                inserts.append((index + 1, operation))
+        for inserted, (index, operation) in enumerate(inserts):
+            migration.operations.insert(inserted + index, operation)
+
+
 def get_system_username():
     """
     Return the current system user's username, or an empty string if the
```

Brief excerpt:

```text
Focus: Does the code in EV-HUNK-004 correctly implement the renaming of default permission codenames and human-readable names for the renamed model, as required by EV-REQ-INPUT?
Counter-evidence: EV-HUNK-004 may only update the codename field but not the human-readable name.; The rename operation might only apply to custom permissions and not default ones.
Review status: not_assessable
```

---

## FQ-002 - business / case-002 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: migration_state, rollback_scope, data_integrity
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Migrating an app to a named migration must unapply later migrations in that app without rolling back dependent migrations in other apps.
```

Focus claim / reviewer question:

```text
Migrating an app to a named migration must unapply later migrations in that app without rolling back dependent migrations in other apps.
Does the migration planner correctly restrict rollback scope to the target app, even when other apps have dependencies on the migrations being unapplied?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-003` docs/releases/1.7.2.txt:68-73
```diff
@@ -68,3 +68,6 @@ Bugfixes
 
 * Made :class:`~django.db.migrations.operations.RenameModel` reversible
   (:ticket:`22248`)
+
+* Avoided unnecessary rollbacks of migrations from other apps when migrating
+  backwards (:ticket:`23410`).
```

Brief excerpt:

```text
Focus: Does the migration planner correctly restrict rollback scope to the target app, even when other apps have dependencies on the migrations being unapplied?
Counter-evidence: No explicit guard against cross-app dependency violation in the planning logic; The test cases focus on simple linear dependencies, not complex webs
Review status: not_assessable
```

---

## FQ-003 - business / case-003 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: promotion_rules, checkout_pricing, api_validation
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Introduce checkout and order promotion predicates that can be used in promotion rules to determine eligibility based on checkout or order-level conditions.
```

Focus claim / reviewer question:

```text
Checkout/order predicates correctly identify eligible promotions without requiring catalogue-level data
Does the implementation of checkout/order predicates (e.g., in EV-HUNK-001) rely on any catalogue-level data that would violate the requirement, and how are edge cases like empty checkouts handled?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` CHANGELOG.md:16-22
```diff
@@ -15,6 +16,7 @@ All notable, unreleased changes to this project will be documented in this file.
 - Add taxes to undiscounted prices - #14095 by @jakubkuc
 - Mark as deprecated: `ordersTotal`, `reportProductSales` and `homepageEvents` - #14806 by @8r2y5
 - Add `identifier` field to App graphql object. Identifier field is the same as Manifest.id field (explicit ID set by the app).
+- Introduce `checkoutAndOrder` promotion rules that allow applying discounts during checkout calculations when the checkout meets certain conditions. - #14696 by @IKarbowiak, @zedzior
 
 ### Saleor Apps
```

Brief excerpt:

```text
Focus: Does the implementation of checkout/order predicates (e.g., in EV-HUNK-001) rely on any catalogue-level data that would violate the requirement, and how are edge cases like empty checkouts handled?
Counter-evidence: No explicit guard against catalogue data leakage in predicate evaluation found yet.
Review status: not_assessable
```

---

## FQ-004 - business / case-005 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: object_permissions, api_write_security, authorization
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Users with only script-view permission and read-only API tokens must receive 403 for DELETE, PUT, and PATCH operations on Script REST endpoints; only permitted execution remains writable.
```

Focus claim / reviewer question:

```text
Users with only script-view permission and read-only API tokens receive 403 for DELETE, PUT, PATCH on Script REST endpoints; execution writable endpoint remains accessible.
Do the implemented permission checks in views.py (EV-HUNK-005, EV-HUNK-006) correctly enforce 403 for DELETE/PUT/PATCH while allowing execution for script-view users with read-only tokens?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-005` netbox/extras/api/views.py:307-350
```diff
@@ -307,30 +307,44 @@ def get_object(self):
         return obj
 
 
-@extend_schema_view(
-    update=extend_schema(request=serializers.ScriptInputSerializer),
-    partial_update=extend_schema(request=serializers.ScriptInputSerializer),
-)
-class ScriptViewSet(ModelViewSet):
+class ScriptViewSet(ListModelMixin, RetrieveModelMixin, BaseViewSet):
+    # Individual scripts are created, modified, and deleted through their module (see ScriptModuleViewSet),
+    # so the standard write actions are intentionally omitted here. Only listing/retrieving a script (GET)
+    # and running one (POST to the detail route) are supported.
     permission_classes = [IsAuthenticatedOrLoginNotRequired]
     queryset = Script.objects.all()
     serializer_class = serializers.ScriptSerializer
     filterset_class = filtersets.ScriptFilterSet
 
-    _ignore_model_permissions = True
     lookup_value_regex = '[^/]+'  # Allow dots
 
-    def initial(self, request, *args, **kwargs):
-        super().initial(request, *args, **kwargs)
+    def get_serializer(self, *args, **kwargs):
+        # A POST to the detail route runs the script, taking ScriptInputSerializer as its request body.
+        # (This is keyed on the request method rather than on self.action, which is unset when generating
+        # OPTIONS metadata.) ScriptInputSerializer is instantiated directly rather than via BaseViewSet,
+        # which would pass it the fields/omit kwargs supported only by BaseModelSerializer.
+        if getattr(self.request, 'method', None) == 'POST':
+            kwargs.setdefault('context', self.get_serializer_context())
+            return serializers.ScriptInputSerializer(*args, **kwargs)
+        return super().get_serializer(*args, **kwargs)
 
-        # Restrict the view's QuerySet to allow only the permitted objects
-        if request.user.is_authenticated:
-            action = 'run' if request.method == 'POST' else 'view'
-            self.queryset = self.queryset.restrict(request.user, action)
+    def get_serializer_context(self):
+        context = super().get_serializer_context()
+
+        # ScriptInputSerializer resolves its field defaults and validates scheduling against the script
+        # being run (set by run() below).
+        context['script'] = getattr(self, 'script', None)
+
+        return context
 
     def _get_script(self, pk):
-        # If pk is numeric, retrieve script by ID
-        if pk.isnumeric():
+        # Retrieve the script by ID if the PK is all decimal digits. (isdecimal() rather than isnumeric(),
+        # as the latter also matches characters which cannot be cast to an integer.)
+        if pk.isdecimal():
+            try:
+                pk = int(pk)
+            except ValueError:
+                raise Http404
             return get_object_or_404(self.queryset, pk=pk)
 
         # Default to retrieval by module & name
```

- `EV-HUNK-006` netbox/extras/api/views.py:355-403
```diff
@@ -341,26 +355,49 @@ def _get_script(self, pk):
 
         return get_object_or_404(self.queryset, module__file_path=f'{module_name}.py', name=script_name)
 
-    def retrieve(self, request, pk):
+    def retrieve(self, request, pk, **kwargs):
         script = self._get_script(pk)
         serializer = serializers.ScriptDetailSerializer(script, context={'request': request})
 
         return Response(serializer.data)
 
-    def post(self, request, pk):
+    @extend_schema(
+        operation_id='extras_scripts_run',
+        request=serializers.ScriptInputSerializer,
+        responses={
+            200: OpenApiResponse(
+                response=serializers.ScriptDetailSerializer,
+                description=_("The script has been enqueued for execution."),
+            ),
+        },
+    )
+    def run(self, request, pk, **kwargs):
         """
         Run a Script identified by its numeric PK or module & name and return the pending Job as the result
         """
+        # Bound to POST on the detail route by ScriptRouter
 
-        script = self._get_script(pk)
+        # Reject read-only tokens before resolving the script, so that an insufficient token is always
+        # reported as such. (Not via TokenWritePermission, which permits token auth only.)
+        if isinstance(request.auth, Token) and not request.auth.write_enabled:
+            raise PermissionDenied(_("This token does not permit write operations (running a script)."))
+
+        # An unauthenticated user can never run a script; report that explicitly, as restrict() below would
+        # match no scripts and yield a misleading 404.
+        if not request.user.is_authenticated:
+            raise PermissionDenied(_("This user does not have permission to run this script."))
+
+        # Running a script is a 'run' operation (not the 'add' that BaseViewSet maps to POST), so restrict
+        # the QuerySet on 'run' before resolving the script. A script the user cannot run yields a 404.
+        self.queryset = self.queryset.model.objects.restrict(request.user, 'run')
+        self.script = script = self._get_script(pk)
 
-        if not request.user.has_perm('extras.run_script', obj=script):
-            raise PermissionDenied("This user does not have permission to run this script.")
+        # A script whose Python class cannot be resolved (e.g. its module has been modified or the script has
+        # been deleted, retaining the record for its jobs) cannot be run
+        if not script.is_executable or script.python_class is None:
+            raise ValidationError(_("This script is not currently executable."))
 
-        input_serializer = serializers.ScriptInputSerializer(
-            data=request.data,
-            context={'script': script}
-        )
+        input_serializer = self.get_serializer(data=request.data)
 
         # Check that at least one RQ worker is running
         if not any_workers_for_queue('default'):
```

- `EV-HUNK-010` netbox/extras/tests/test_api.py:1502-1704
```diff
@@ -1473,6 +1502,203 @@ def test_schedule_script_when_disabled(self):
             # Restore the original setting for other tests
             self.TestScriptClass.Meta.scheduling_enabled = original
 
+    def test_run_script_without_permission(self):
+        """
+        A user permitted to view a script but not to run it must not be able to enqueue it. (The script is
+        excluded from the restricted QuerySet, so the request yields a 404.)
+        """
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+
+        # setUp() grants only extras.view_script
+        with disable_warnings('django.request'):
+            response = self.client.post(self.url, payload, format='json', **self.header)
+        self.assertHttpStatus(response, status.HTTP_404_NOT_FOUND)
+        self.assertFalse(Job.objects.exists())
+
+        # Granting the run permission permits the same request
+        self.add_permissions('extras.run_script')
+        response = self.client.post(self.url, payload, format='json', **self.header)
+        self.assertHttpStatus(response, status.HTTP_200_OK)
+        self.assertTrue(Job.objects.exists())
+
+    @override_settings(LOGIN_REQUIRED=False, EXEMPT_VIEW_PERMISSIONS=['*'])
+    def test_run_script_anonymous(self):
+        """
+        An unauthenticated user must be told that running a script is not permitted, rather than that the
+        script does not exist.
+        """
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+
+        with disable_warnings('django.request'):
+            response = self.client.post(self.url, payload, format='json')
+        self.assertHttpStatus(response, status.HTTP_403_FORBIDDEN)
+        self.assertFalse(Job.objects.exists())
+
+    def test_run_script_read_only_token(self):
+        """
+        Running a script is a write operation and must be rejected for a read-only token.
+        """
+        self.add_permissions('extras.run_script')
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+
+        # A write-disabled token should be rejected
+        ro_token = Token.objects.create(version=2, user=self.user, write_enabled=False)
+        ro_header = {'HTTP_AUTHORIZATION': f'Bearer {TOKEN_PREFIX}{ro_token.key}.{ro_token.token}'}
+        response = self.client.post(self.url, payload, format='json', **ro_header)
+        self.assertHttpStatus(response, status.HTTP_403_FORBIDDEN)
+
+        # The default (write-enabled) token should succeed
+        response = self.client.post(self.url, payload, format='json', **self.header)
+        self.assertHttpStatus(response, status.HTTP_200_OK)
+
+    def test_run_script_read_only_token_without_permission(self):
+        """
+        A read-only token is rejected before the script is resolved, so an insufficient token is reported as
+        such regardless of the user's permission to run the script.
+        """
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+
+        # setUp() grants only extras.view_script
+        ro_token = Token.objects.create(version=2, user=self.user, write_enabled=False)
+        ro_header = {'HTTP_AUTHORIZATION': f'Bearer {TOKEN_PREFIX}{ro_token.key}.{ro_token.token}'}
+        response = self.client.post(self.url, payload, format='json', **ro_header)
+        self.assertHttpStatus(response, status.HTTP_403_FORBIDDEN)
+
+    def test_run_script_not_executable(self):
+        """
+        A script whose Python class cannot be resolved must be rejected, not raise an exception.
+        """
+        self.add_permissions('extras.run_script')
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+
+        # Simulate a script whose class can no longer be found in its module
+        class_patch = patch.object(Script, 'python_class', None)
+        class_patch.start()
+        self.addCleanup(class_patch.stop)
+
+        response = self.client.post(self.url, payload, format='json', **self.header)
+        self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
+        self.assertFalse(Job.objects.exists())
+
+    def test_run_script_by_module_and_name(self):
+        """
+        A script identified by its module & name (rather than by its PK) must also be runnable.
+        """
+        self.add_permissions('extras.run_script')
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+        script = Script.objects.first()
+        url = reverse('extras-api:script-detail', kwargs={'pk': f'script.{script.name}'})
+
+        response = self.client.post(url, payload, format='json', **self.header)
+
+        self.assertHttpStatus(response, status.HTTP_200_OK)
+        self.assertEqual(response.data['id'], script.pk)
+        self.assertTrue(Job.objects.exists())
+
+    def test_run_script_format_suffix(self):
+        """
+        The format-suffix variants of the detail route (e.g. /1.json) must dispatch to run().
+        """
+        self.add_permissions('extras.run_script')
+        payload = {'data': {'var1': 'hello', 'var2': 1, 'var3': False}, 'commit': True}
+        script = Script.objects.first()
+        lookups = (script.pk, f'script.{script.name}')
+
+        for lookup in lookups:
+            with self.subTest(lookup=lookup):
+                url = reverse('extras-api:script-detail', kwargs={'pk': lookup, 'format': 'json'})
+
+                response = self.client.post(url, payload, format='json', **self.header)
+
+                self.assertHttpStatus(response, status.HTTP_200_OK)
+                self.assertEqual(response.data['id'], script.pk)
+
+        self.assertEqual(Job.objects.count(), len(lookups))
+
+    def test_modify_script_methods_disabled(self):
+        """
+        Individual scripts are created, modified, and deleted through their module, so PUT/PATCH/DELETE on
+        the script endpoint are not supported (even for a user holding the corresponding permissions).
+        """
+        self.add_permissions('extras.change_script', 'extras.delete_script')
+        script = Script.objects.first()
+
+        for method in ('put', 'patch', 'delete'):
+            with self.subTest(method=method):
+                with disable_warnings('django.request'):
+                    response = getattr(self.client, method)(self.url, {}, format='json', **self.header)
+                self.assertHttpStatus(response, status.HTTP_405_METHOD_NOT_ALLOWED)
+
+        # The script must remain untouched
+        self.assertTrue(Script.objects.filter(pk=script.pk).exists())
+
+    def test_create_script_disabled(self):
+        """
+        Scripts cannot be created via the API: POST is mapped only on the detail route (to run a script),
+        and must be neither permitted nor advertised on the list route.
+        """
+        self.add_permissions('extras.add_script')
+        list_url = reverse('extras-api:script-list')
+
+        with disable_warnings('django.request'):
+            response = self.client.post(list_url, {}, format='json', **self.header)
+        self.assertHttpStatus(response, status.HTTP_405_METHOD_NOT_ALLOWED)
+
+        # OPTIONS must not advertise a create action for the list route
+        response = self.client.options(list_url, **self.header)
+        self.assertHttpStatus(response, status.HTTP_200_OK)
+        self.assertNotIn('POST', response.data.get('actions', {}))
+
+    def test_options_detail_route(self):
+        """
+        POST on the detail route runs a script, so its OPTIONS metadata must describe the run input
+        rather than the Script model's own fields.
+        """
+        self.add_permissions('extras.run_script')
+
+        response = self.client.options(self.url, **self.header)
+        self.assertHttpStatus(response, status.HTTP_200_OK)
+        post_fields = response.data['actions']['POST']
+        self.assertIn('data', post_fields)
+        self.assertIn('commit', post_fields)
+        self.assertNotIn('module', post_fields)
+        self.assertNotIn('name', post_fields)
+
+    def test_options_detail_route_dynamic_fields(self):
+        """
+        The run input serializer does not support the fields/omit query parameters, but their presence must
+        not break the generation of OPTIONS metadata.
+        """
+        self.add_permissions('extras.run_script')
+
+        for query in ('fields=id', 'omit=id'):
+            with self.subTest(query=query):
+                response = self.client.options(f'{self.url}?{query}', **self.header)
+
+                self.assertHttpStatus(response, status.HTTP_200_OK)
+                self.assertIn('data', response.data['actions']['POST'])
+
+    def test_unsupported_method(self):
+        """
+        A request using an HTTP method which maps to no action must be rejected with a 405.
+        """
+        with disable_warnings('django.request'):
+            response = self.client.trace(self.url, **self.header)
+        self.assertHttpStatus(response, status.HTTP_405_METHOD_NOT_ALLOWED)
+
+    def test_get_script_invalid_pk(self):
+        """
+        A PK which cannot be cast to an integer must yield a 404, not a server error. This covers numeric (but
+        non-decimal) characters, as well as a decimal value too long for Python to convert.
+        """
+        for pk in ('½', '1' * 5000):
+            with self.subTest(pk=pk[:10]):
+                url = reverse('extras-api:script-detail', kwargs={'pk': pk})
+
+                with disable_warnings('django.request'):
+                    response = self.client.get(url, **self.header)
+                self.assertHttpStatus(response, status.HTTP_404_NOT_FOUND)
+
 
 class CreatedUpdatedFilterTestCase(APITestCase):
```

Brief excerpt:

```text
Focus: Do the implemented permission checks in views.py (EV-HUNK-005, EV-HUNK-006) correctly enforce 403 for DELETE/PUT/PATCH while allowing execution for script-view users with read-only tokens?
Counter-evidence: Check if any view action bypasses permissions due to viewset-level configuration (EV-HUNK-005, EV-HUNK-006).
Review status: not_assessable
```

---

## FQ-005 - business / case-006 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: channel_privacy, authorization, information_disclosure
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
When a requested channel name conflicts with a channel the actor cannot access, creation or rename APIs must return a permission-denied response without revealing that channel's existence, name, or archived state.
```

Focus claim / reviewer question:

```text
The code changes may inadvertently reveal channel existence, name, or archived state when a name conflict occurs with an inaccessible channel.
Does the error handling in stream_create.ts (EV-HUNK-002) avoid leaking any information about the existing channel (e.g., its name or archived status) when responding with a permission-denied error?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-002` web/src/stream_create.ts:415-429
```diff
@@ -415,16 +415,15 @@ function create_stream(): void {
             // The rest of the work is done via the subscribe event we will get
         },
         error(xhr): void {
-            const error_message = z.object({msg: z.optional(z.string())}).parse(xhr.responseJSON);
-            if (error_message?.msg?.includes("access")) {
-                // If we can't access the stream, we can safely
-                // assume it's a duplicate stream that we are not invited to.
-                //
-                // BUG: This check should be using error codes, not
-                // parsing the error string, so it works correctly
-                // with i18n.  And likely we should be reporting the
-                // error text directly rather than turning it into
-                // "Error creating channel"?
+            const parsed_error = z
+                .object({code: z.optional(z.string())})
+                .safeParse(xhr.responseJSON);
+
+            if (parsed_error.success && parsed_error.data.code === "PERMISSION_DENIED") {
+                // If we can't access the stream, we can safely assume it's a
+                // duplicate channel we cannot access (private or archived). We
+                // don't know whether it's archived, so we use the generic
+                // non-archived copy to avoid leaking that information.
                 const rendered_error = render_channel_name_conflict_error({
                     stream_id: undefined,
                     is_archived: false,
```

Brief excerpt:

```text
Focus: Does the error handling in stream_create.ts (EV-HUNK-002) avoid leaking any information about the existing channel (e.g., its name or archived status) when responding with a permission-denied error?
Counter-evidence: The exception message in zerver/lib/exceptions.py (EV-HUNK-004) might include channel name.; The existing test cases in EV-HUNK-012 through EV-HUNK-019 may already verify that no information is leaked.
Review status: not_assessable
```

---

## FQ-006 - business / case-011 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: object_permissions, nested_api_write, authorization
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Enforce object permissions for nested API references
```

Focus claim / reviewer question:

```text
Enforce object permissions for nested API references
Does the implementation in rest-api.md (EV-HUNK-001) correctly enforce view permissions when resolving nested objects?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` docs/integrations/rest-api.md:168-176
```diff
@@ -168,6 +168,9 @@ Or by a set of attributes which uniquely identify the rack:
 
 Note that if the provided parameters do not return exactly one object, a validation error is raised.
 
+!!! note "Permissions"
+    When a related object is referenced by a set of attributes, the lookup is restricted to only those objects which the requesting user has permission to view. This prevents the enumeration of objects by their attributes. Referencing a related object directly by its numeric ID is always permitted, regardless of the user's view permissions for that object.
+
 ### Generic Relations
 
 Some objects within NetBox have attributes which can reference an object of multiple types, known as _generic relations_. For example, an IP address can be assigned to either a device interface _or_ a virtual machine interface. When making this assignment via the REST API, we must specify two attributes:
```

Brief excerpt:

```text
Focus: Does the implementation in rest-api.md (EV-HUNK-001) correctly enforce view permissions when resolving nested objects?
Counter-evidence: No code evidence confirms permission check in nested resolution
Review status: not_assessable
```

---

## FQ-007 - business / case-012 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: idempotency, message_delivery, network_retry
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
A retried send request with the same local_id and queue_id must not persist a second logical message.
```

Focus claim / reviewer question:

```text
A retried send request with the same local_id and queue_id must not persist a second logical message.
Does the idempotency logic correctly check for an existing persisted message on retry, and prevent duplicate insertion?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-003` docs/subsystems/idempotency.md:1-133
```diff
@@ -0,0 +1,133 @@
+# Idempotency system
+
+Idempotency is the property of an operation where applying it multiple times yields the same intended result as applying it just once.
+
+The goal of this system is to ensure idempotency for non-idempotent HTTP methods (e.g., `POST` request). The client generates a UUID and includes it in the `Idempotency-Key` request header. The server processes the request normally, then caches that request's successful or failed `non-5xx` response, using its key as the identifier. Requests with a key that the server saw before get the cached (successful/failed) response of the previous request, effectively preventing duplicate work.
+
+The system only works when the operation we want to be idempotent is within the scope of an endpoint.
+
+Applied currently to message sending via `POST` requests to `/json/messages`.
+
+## `Idempotency-Key` request header
+
+The header we use as the identifier of a request in our idempotency system; technically, we identify a request by 3 fields (realm, user, and the key), however, the key is the relevant part in this documentation.
+
+**Note:** `Idempotency-Key` header is optional for all endpoints and the server still proceeds normally if the header is omitted.
+
+## Backend implementation details
+
+The main logic of this system is implemented in `zerver/lib/idempotent_request.py`. It has 2 decorators called in order: `@idempotent_endpoint` and `@idempotent_work`.
+
+### `@idempotent_endpoint`
+
+Currently decorating the view `send_message_backend`.
+
+Decorates a view and the 1st entrance to this system; explicitly saying that the whole system is relevant ONLY for a request hitting an endpoint.
+
+This decorator is responsible for:
+
+1. Ensuring the key is a valid UUID, without enforcing a specific version.
+2. Inserting a row, initially representing a not-yet-attempted work. And it expects an already existing row in case of duplicate requests.
+3. Catching and caching any raised non-transient json error,
+   and marking the work as failed.
+
+### `@idempotent_work`
+
+Currently decorating `do_send_messages`.
+
+Decorates the actual work we want to ensure idempotency for, and to more finely control the start and the end of a transaction.
+
+It handles concurrency by locking the corresponding row during the transaction, ensuring only one request is doing the work at a given time. Will raise `LockedError` if another request with the same key is concurrently in progress.
+
+We have 3 cases:
+
+1. **New work**: proceeds with the work and caches the result.
+2. **Duplicate succeeded work**: returns the cached result.
+3. **Duplicate failed work**: raises the cached error (non-transient error).
+
+## Retried vs Replayed request
+
+### Replayed request
+
+Something (a buggy network, a browser, or a proxy) somewhere along the request path to the server **incorrectly** replays the `HTTP` request. In this case, we never want to change the key, and we wouldn't be able to change it anyway, since the request would have already left the client. **This is the main duplicate request issue (but not the only) that this system solves**.
+
+### Retried request
+
+An aware client (e.g., web app, mobile app) **intentionally** retrying the request upon receiving an error (`5xx` or `4xx`). It's the client's responsibility to decide whether to keep or change the key when retrying the request. The client should handle `4xx` and `5xx` errors differently:
+
+## Expected vs Unexpected failure
+
+In the context of this system, we differentiate between `4xx` and `5xx`, and we handle them differently:
+
+### 4xx validation error
+
+**Something expected**, the server handles the request correctly and returns a response to the client, **but the request itself is invalid** and therefore refused. This can happen in case the client sends invalid data or because the server's validation (e.g., checking user's permission to post to a stream) for that request changes. In this case, retrying the exact same request wouldn't make much sense because something in that invalid request must change, so the client should first modify the request and retry it with a **different key** with the hope it will be valid. **Changing the key** is important to avoid getting the cached response of the previous request.
+
+### 5xx Server/Network error
+
+**Something unexpected** occurs somewhere in the request's cycle preventing the client from receiving the expected response:
+
+1. A network error preventing the request from reaching the server or the response from reaching the client.
+2. A server error/crash before or after completing the work.
+
+In either case, the client has no idea of whether the work was completed or not because something unexpectedly failed (as opposed to an expected validation error) and should be retried as it is. Therefore, the client **must** retry the same request using the **same key**.
+
+**Note:** Zulip web app retries the request using the **same** key in case of `5xx` errors, but **changes** the key in case of `4xx` errors.
+
+## Cases
+
+We have **9** different cases all of which are carefully tested inside
+`zerver/tests/test_idempotent_request.py`:
+
+### 1. Successful request
+
+Our happy path and most common case. The server processes the request normally and caches its successful response. Any incoming duplicate requests receive that same cached response, effectively achieving idempotency and preventing redoing of the work.
+
+### 2. Early validation error
+
+When a request fails validation early before the actual work (i.e. [@idempotent_work](#idempotent_work)) is attempted. Some requests (e.g., POST `/json/messages`) are validated early before their corresponding work (typically a transactional code) is attempted.
+In this case, we still cache the response error (because of how the system is designed), **but** duplicate requests would get validated exactly as the original request because we never get to [@idempotent_work](#idempotent_work) which would check for the cached response, deserialize, and return it.
+
+### 3. Validation error during the work
+
+When a request fails validation within the scope of [@idempotent_work](#idempotent_work). In this case we catch the error and cache its response, so duplicate requests would get that cached response (as opposed to the previous case) and we wouldn't need to redo the validation.
+
+### 4. Validation error after successful work
+
+When a request fails validation after the work has already completed and committed (i.e., after [@idempotent_work](#idempotent_work))
+
+This is a rare case and we don't have a real case for it yet;
+this doesn't apply to the message sending path since there is no validation check that would
+raise a post-send `4xx` failure after the message is sent.
+
+By this system design, the work is preferred to be the final fallible operation, but that's not guaranteed. That's why we test and document this behavior and developers should be aware of this nuance especially when applying this system to other endpoints.
+
+### 5. Different requests having the same key
+
+When a confused client reuses the same key for a different request.
+Currently, we identify a request by its key and not by its parameters, so in this case, the 2nd different request will receive the cached response of the 1st one. It's the client's responsibility to change the key when issuing a different request.
+
+### 6. Validation changes for the same request
+
+When server validation for the same request changes. For example, a user's permission to post to a channel changes, between the first and retried request.
+
+**a. Request initially fails validation but passes it on retry.**
+
+In this case, the client should retry the request with a different key (see [4xx validation error](#4xx-validation-error)) to get the new response that reflects the new validation, otherwise, retrying with the same key would return the old cached response reflecting the old validation.
+
+**b. Request initially passes validation but fails on retry.**
+
+Similar to previous case, **except** when the failed validation is [Early validation error](#2-early-validation-error), in which case retrying with the same or a different key would have no effect, and the client would get the response (un-cached) that reflects the new validation anyway.
+
+### 7. Server/network error before attempting/completing the work
+
+A network error preventing the request from reaching the server or a server error after receiving the request but before completing the work. Since the work was never completed, it makes no difference to idempotency whether the client retries the request with the same or a different key. **However** the client has no idea of that (it just receives an ambiguous `5xx` error), and should ideally retry the request with the **same** key in case the work was actually completed (next case).
+
+### 8. Server/network error after successfully completing the work
+
+This is a special case where the request is processed and cached successfully
+by the server, but failed (due to [5xx Server/Network error](#5xx-servernetwork-error)) to reach the client. Like the previous case, the client doesn't know whether the request was successful or not, and should retry the request with the same key to get the result of the previously **unreceived** successful response.
+
+### 9. Concurrent request
+
+If a server receives a request while another request with the same key is doing the work within the scope of [@idempotent_work](#idempotent_work), that 2nd request will be refused and will receive a `409` conflict error response.
```

Brief excerpt:

```text
Focus: Does the idempotency logic correctly check for an existing persisted message on retry, and prevent duplicate insertion?
Counter-evidence: No explicit check found in code snippets; Potential race condition if two requests arrive simultaneously
Review status: not_assessable
```

---

## FQ-008 - business / case-013 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: private_project, authorization, information_disclosure
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
The system must prevent unauthenticated or unauthorized callers from accessing private-project member or workflow metadata via filter-data endpoints.
```

Focus claim / reviewer question:

```text
check_permissions using HasProjectPerm in filter-data endpoints prevents unauthorized access to private-project member/workflow metadata
Does the HasProjectPerm implementation correctly differentiate between authenticated non-members and unauthenticated users across all endpoints (epics, issues, tasks, user stories), and are there any edge cases where metadata might leak?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` taiga/projects/epics/api.py:148-154
```diff
@@ -148,6 +148,7 @@ def update(self, request, *args, **kwargs):
     def filters_data(self, request, *args, **kwargs):
         project_id = request.QUERY_PARAMS.get("project", None)
         project = get_object_or_error(Project, request.user, id=project_id)
+        self.check_permissions(request, "filters_data", project)
 
         filter_backends = self.get_filter_backends()
         statuses_filter_backends = (f for f in filter_backends if f != filters.StatusesFilter)
```

Brief excerpt:

```text
Focus: Does the HasProjectPerm implementation correctly differentiate between authenticated non-members and unauthenticated users across all endpoints (epics, issues, tasks, user stories), and are there any edge cases where metadata might leak?
Counter-evidence: No evidence of 401 vs 403 distinction enforcement across all modified endpoints; Potential inconsistencies in permission checks if HasProjectPerm is not uniformly applied
Review status: not_assessable
```

---

## FQ-009 - business / case-014 / requirement_diff / focus 1

- Input level: `L1`
- Scenario: archived_project, workflow_state, role_permissions
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Prevent edits to archived projects
```

Focus claim / reviewer question:

```text
Prevent edits to archived projects
Does the archive check in mixins.py correctly prevent all edit operations (e.g., CRUD on issues, tasks, wikis) for archived projects?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` taiga/base/api/mixins.py:287-315
```diff
@@ -287,3 +287,29 @@ def pre_conditions_on_delete(self, obj):
 class BlockedByProjectMixin(BlockeableSaveMixin, BlockeableDeleteMixin):
     def is_blocked(self, obj):
         return obj.project is not None and obj.project.blocked_code is not None
+
+
+class ArchivedModelMixin:
+    def is_archived(self, obj):
+        raise NotImplementedError("is_archived must be overridden")
+
+    def pre_conditions_archived(self, obj):
+        # Raises permission exception
+        if obj is not None and self.is_archived(obj):
+            raise exc.PermissionDenied(_("Archived element"))
+
+class ArchivedSaveMixin(ArchivedModelMixin):
+    def pre_conditions_on_save(self, obj):
+        # Called on create and update calls
+        self.pre_conditions_archived(obj)
+        super().pre_conditions_on_save(obj)
+
+class ArchivedDeleteMixin(ArchivedModelMixin):
+    def pre_conditions_on_delete(self, obj):
+        # Called on destroy calls
+        self.pre_conditions_archived(obj)
+        super().pre_conditions_on_delete(obj)
+
+class ArchivedByProjectMixin(ArchivedSaveMixin, ArchivedDeleteMixin):
+    def is_archived(self, obj):
+        return obj.project is not None and obj.project.is_archived
```

Brief excerpt:

```text
Focus: Does the archive check in mixins.py correctly prevent all edit operations (e.g., CRUD on issues, tasks, wikis) for archived projects?
Counter-evidence: EV-HUNK-001 only shows the base mixin check; it may not be consistently applied across all entity endpoints
Review status: not_assessable
```

---

## FQ-010 - business / case-007 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: workflow_idempotency, concurrent_requests, state_transition
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Guard concurrent workflow approval actions: A duplicate approval POST or retry must not revert a just-published page to draft or crash after the workflow task has already completed.
```

Focus claim / reviewer question:

```text
Guard concurrent workflow approval actions: A duplicate approval POST or retry must not revert a just-published page to draft or crash after the workflow task has already completed.
Has the code in EV-HUNK-004 and EV-HUNK-005 properly handled concurrency control to prevent duplicate approval POSTs from reverting a published page to draft or causing a crash?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-004` wagtail/admin/views/generic/mixins.py:590-600
```diff
@@ -590,6 +590,11 @@ def cancel_workflow_action(self):
         return None
 
     def workflow_action_action(self):
+        # Guard against duplicate POSTs racing the view: if the workflow task
+        # has been completed by a concurrent request, skip gracefully.
+        if not self.current_workflow_task:
+            return None
+
         extra_workflow_data_json = self.request.POST.get(
             "workflow-action-extra-data", "{}"
         )
```

- `EV-HUNK-005` wagtail/admin/views/pages/edit.py:867-883
```diff
@@ -867,6 +867,17 @@ def restart_workflow_action(self):
         return self.redirect_away()
 
     def perform_workflow_action(self):
+        # Guard against duplicate POSTs racing EditView: if the workflow task
+        # is already gone (the concurrent winning request already completed the
+        # workflow), redirect gracefully rather than reverting the just-published
+        # page to draft or raising AttributeError on current_workflow_task.
+        if not self.page.current_workflow_task:
+            messages.info(
+                self.request,
+                _("This page has already been moderated."),
+            )
+            return self.redirect_away()
+
         self.page = self.form.save(commit=not self.page.live)
         self.subscription.save()
```

Brief excerpt:

```text
Focus: Has the code in EV-HUNK-004 and EV-HUNK-005 properly handled concurrency control to prevent duplicate approval POSTs from reverting a published page to draft or causing a crash?
Counter-evidence: EV-HUNK-002 and EV-HUNK-006 only add template UI elements and do not address server-side idempotency.; EV-HUNK-003 tests a new reject action but does not explicitly test duplicate approval scenario.
Review status: not_assessable
```

---

## FQ-011 - business / case-008 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: partial_payments, refunds, provider_compatibility
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
System must support partial payment and refund workflows across orders, payment providers, refunds, API responses, and order changes, accurately reflecting pending, underpaid, and overpaid balances.
```

Focus claim / reviewer question:

```text
System must support partial payment and refund workflows across orders, payment providers, refunds, API responses, and order changes, accurately reflecting pending, underpaid, and overpaid balances.
Does the API documentation (EV-HUNK-001) clearly specify how partial payment and refund states—including pending, underpaid, and overpaid balances—must be reflected in API responses, and does it define error handling for mismatched states?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` doc/development/api/payment_2.0.rst:1-127
```diff
@@ -0,0 +1,127 @@
+.. highlight:: python
+   :linenothreshold: 5
+
+.. _`payment2.0`:
+
+Porting a payment provider from pretix 1.x to pretix 2.x
+========================================================
+
+In pretix 2.x, we changed large parts of the payment provider API. This documentation details the changes we made
+and shows you how you can make an existing pretix 1.x payment provider compatible with pretix 2.x
+
+Conceptual overview
+-------------------
+
+In pretix 1.x, an order was always directly connected to a payment provider for the full life of an order. As long as
+an order was unpaid, this could still be changed in some cases, but once an order was paid, no changes to the payment
+provider were possible any more. Additionally, the internal state of orders allowed orders only to be fully paid or
+not paid at all. This leads to a couple of consequences:
+
+* Payment-related functions (like "execute payment" or "do a refund") always operated on full orders.
+
+* Changing the total of an order was basically impossible once an order was paid, since there was no concept of
+  partial payments or partial refunds.
+
+* Payment provider plugins needed to take complicated steps to detect cases that require human intervention, like e.g.
+
+  * An order has expired, no quota is left to revive it, but a payment has been received
+
+  * A payment has been received for a canceled order
+
+  * A payment has been received for an order that has already been paid with a different payment method
+
+  * An external payment service notified us of a refund/dispute
+
+  We noticed that we copied and repeated large portions of code in all our official payment provider plugins, just
+  to deal with some of these cases.
+
+* Sometimes, there is the need to mark an order as refunded within pretix, without automatically triggering a refund
+  with an external API. Every payment method needed to implement a user interface for this independently.
+
+* If a refund was not possible automatically, there was no way user to track which payments actually have been refunded
+  manually and which are still left to do.
+
+* When the payment with one payment provider failed and the user changed to a different payment provider, all
+  information about the first payment was lost from the order object and could only be retrieved from order log data,
+  which also made it hard to design a data shredder API to get rid of this data.
+
+In pretix 2.x, we introduced two new models, :py:class:`OrderPayment <pretix.base.models.OrderPayment>` and
+:py:class:`OrderRefund <pretix.base.models.OrderRefund>`. Each instance of these is connected to an order and
+represents one single attempt to pay or refund a specific amount of money. Each one of these has an individual state,
+can individually fail or succeed, and carries an amount variable that can differ from the order total.
+
+This has the following advantages:
+
+* The system can now detect orders that are over- or underpaid, independent of the payment providers in use.
+
+* Therefore, we can now allow partial payments, partial refunds, and changing paid orders, and automatically detect
+  the cases listed above and notify the user.
+
+Payment providers now interact with those payment and refund objects more than with orders.
+
+Your to-do list
+---------------
+
+Payment processing
+""""""""""""""""""
+
+* The method ``BasePaymentProvider.order_pending_render`` has been removed and replaced by a new
+  ``BasePaymentProvider.payment_pending_render(request, payment)`` method that is passed an ``OrderPayment``
+  object instead of an ``Order``.
+
+* The method ``BasePaymentProvider.payment_perform`` has been removed and replaced by a new method
+  ``BasePaymentProvider.execute_payment(request, payment)`` that is passed an ``OrderPayment``
+  object instead of an ``Order``.
+
+* The function ``pretix.base.services.mark_order_paid`` has been removed, instead call ``payment.confirm()``
+  on a pending ``OrderPayment`` object. If no further payments are required for this order, this will also
+  mark the order as paid automatically. Note that ``payment.confirm()`` can still throw a ``QuotaExceededException``,
+  however it will still mark the payment as complete (not the order!), so you should catch this exception and
+  inform the user, but not abort the transaction.
+
+* A new property ``BasePaymentProvider.abort_pending_allowed`` has been introduced. Only if set, the user will
+  be able to retry a payment or switch the payment method when the order currently has a payment object in
+  state ``"pending"``. This replaces ``BasePaymentProvider.order_can_retry``, which no longer exists.
+
+* The methods ``BasePaymentProvider.retry_prepare`` and ``BasePaymentProvider.order_prepare`` have both been
+  replaced by a new method ``BasePaymentProvider.payment_prepare(request, payment)`` that is passed an ``OrderPayment``
+  object instead of an ``Order``. **Keep in mind that this payment object might have an amount property that
+  differs from the order total, if the order is already partially paid.**
+
+* The method ``BasePaymentProvider.order_paid_render`` has been removed.
+
+* The method ``BasePaymentProvider.order_control_render`` has been removed and replaced by a new method
+  ``BasePaymentProvider.payment_control_render(request, payment)`` that is passed an ``OrderPayment``
+  object instead of an ``Order``.
+
+* There's no need to manually deal with excess payments or duplicate payments anymore, just setting the ``OrderPayment``
+  methods to the correct state will do the job.
+
+Creating refunds
+""""""""""""""""
+
+* The methods ``BasePaymentProvider.order_control_refund_render`` and ``BasePaymentProvider.order_control_refund_perform``
+  have been removed.
+
+* Two new boolean methods ``BasePaymentProvider.payment_refund_supported(payment)`` and ``BasePaymentProvider.payment_partial_refund_supported(payment)``
+  have been introduced. They should be set to return ``True`` if and only if the payment API allows to *automatically*
+  transfer the money back to the customer.
+
+* A new method ``BasePaymentProvider.execute_refund(refund)`` has been introduced. This method is called using a
+  ``OrderRefund`` object in ``"created"`` state and is expected to transfer the money back and confirm success with
+  calling ``refund.done()``. This will only ever be called if either ``BasePaymentProvider.payment_refund_supported(payment)``
+  or ``BasePaymentProvider.payment_partial_refund_supported(payment)`` return ``True``.
+
+Processing external refunds
+"""""""""""""""""""""""""""
+
+* If e.g. a webhook API notifies you that a payment has been disputed or refunded with the external API, you are
+  expected to call ``OrderPayment.create_external_refund(self, amount, execution_date, info='{}')`` on this payment.
+  This will create and return an appropriate ``OrderRefund`` object and send out a notification. However, it will not
+  mark the order as refunded, but will ask the event organizer for a decision.
+
+Data shredders
+""""""""""""""
+
+* The method ``BasePaymentProvider.shred_payment_info`` is no longer passed an order, but instead **either**
+  an ``OrderPayment`` **or** an ``OrderRefund``.
```

Brief excerpt:

```text
Focus: Does the API documentation (EV-HUNK-001) clearly specify how partial payment and refund states—including pending, underpaid, and overpaid balances—must be reflected in API responses, and does it define error handling for mismatched states?
Counter-evidence: The mapping shows that key implementation files (e.g., models, services, payment providers) are omitted (omitted_files), so the API documentation might not be fully aligned with actual behavior.; Test coverage (EV-HUNK-004) might reveal scenarios where the system does not correctly reflect balances, but no specific test evidence is directly cited for misreporting.
Review status: not_assessable
```

---

## FQ-012 - business / case-009 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: object_permissions, visibility_parity, feature_flag
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
The system shall implement a feature-flagged shared CTE optimization to reduce repeated user permission derivations without altering visible work-package and project results.
```

Focus claim / reviewer question:

```text
The feature-flagged shared CTE optimization does not alter visible work-package and project results.
Is there any direct test or guard ensuring that the new CTE code path produces identical results to the old non-CTE code path?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` app/models/projects/scopes/allowed_to.rb:68-83
```diff
@@ -68,6 +68,16 @@ def allowed_to_member_union(user, permissions, entity_types: []) # rubocop:disab
                                   allowed_to_non_member_relation(user, permissions).select(*non_member_selects).arel)
       end
 
+      # Wraps the member-permission UNION in a provider so it can be hoisted into a
+      # shared CTE. Identical derivations share an alias derived from the rendered SQL.
+      # Public because WorkPackages.allowed_to emits it for the member_projects CTE too.
+      def allowed_to_member_union_provider(user, permissions, entity_types: [])
+        body = allowed_to_member_union(user, permissions, entity_types:).to_sql
+        alias_name = "user_permissions_#{Digest::SHA256.hexdigest(body)[0, 16]}"
+
+        OpenProject::ActiveRecordExtensions::CteProvider.new(model: Project, with: alias_name, body:)
+      end
+
       private
 
       def allowed_to_non_member_relation(user, permissions)
```

Brief excerpt:

```text
Focus: Is there any direct test or guard ensuring that the new CTE code path produces identical results to the old non-CTE code path?
Counter-evidence: The mapping claim explicitly states equivalence, but no direct regression test passing both paths is cited.
Review status: not_assessable
```

---

## FQ-013 - business / case-010 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: approval_workflow, state_reentry, notification_integrity
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Send a workflow email when a document re-enters approval.
```

Focus claim / reviewer question:

```text
Send a workflow email when a document re-enters approval.
Does the workflow email logic correctly identify re-entry cases and trigger a new notification without suppression by completed historical actions?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` frappe/workflow/doctype/workflow/test_workflow.py:115-176
```diff
@@ -115,6 +115,62 @@ def test_if_workflow_actions_were_processed_using_role(self):
 		self.assertEqual(len(workflow_actions), 1)
 		self.assertEqual(workflow_actions[0].status, "Completed")
 
+	def add_approver(self):
+		"""Give the workflow a mail recipient other than the document owner."""
+		user = frappe.get_doc("User", "test2@example.com")
+		user.add_roles("Test Approver", "System Manager")
+		self.addCleanup(user.remove_roles, "Test Approver", "System Manager")
+
+	def test_workflow_action_recreated_when_state_is_re_entered(self):
+		"""A document coming back to a state it already left needs a fresh action and notification."""
+		self.add_approver()
+
+		def open_states():
+			return frappe.get_all(
+				"Workflow Action",
+				filters={"reference_doctype": "ToDo", "reference_name": todo.name, "status": "Open"},
+				pluck="workflow_state",
+			)
+
+		with patch("frappe.sendmail") as sendmail:
+			todo = create_new_todo()
+			self.assertEqual(open_states(), ["Pending"])
+			self.assertTrue(sendmail.called)
+
+			apply_workflow(todo, "Reject")
+			self.assertEqual(open_states(), ["Rejected"])
+
+			sendmail.reset_mock()
+			apply_workflow(todo, "Review")
+			self.assertEqual(open_states(), ["Pending"])
+			self.assertTrue(sendmail.called)
+
+		actions = frappe.get_all(
+			"Workflow Action",
+			filters={"reference_doctype": "ToDo", "reference_name": todo.name, "workflow_state": "Pending"},
+			pluck="status",
+			order_by="creation asc",
+		)
+		self.assertEqual(actions, ["Completed", "Open"])
+
+	def test_workflow_action_not_duplicated_on_resave(self):
+		"""Saving without leaving the state must not create another action or resend the email."""
+		self.add_approver()
+
+		with patch("frappe.sendmail") as sendmail:
+			todo = create_new_todo()
+			sendmail.reset_mock()
+
+			todo.description = "edited " + random_string(10)
+			todo.save()
+
+			self.assertFalse(sendmail.called)
+
+		actions = frappe.get_all(
+			"Workflow Action", filters={"reference_doctype": "ToDo", "reference_name": todo.name}
+		)
+		self.assertEqual(len(actions), 1)
+
 	def test_if_workflow_set_on_action(self):
 		dt = create_new_submittable_doctype()
 		workflow = create_submittable_workflow(dt.name)
```

- `EV-HUNK-002` frappe/workflow/doctype/workflow_action/workflow_action.py:452-466
```diff
@@ -452,12 +452,15 @@ def get_confirm_workflow_action_url(doc, action, user):
 
 
 def is_workflow_action_already_created(doc):
+	# Only an open action means the current state is already being acted upon. Completed ones must not
+	# block, or a document re-entering a state it has left gets no new action and no notification.
 	return frappe.db.exists(
 		{
 			"doctype": "Workflow Action",
 			"reference_name": doc.get("name"),
 			"reference_doctype": doc.get("doctype"),
 			"workflow_state": get_doc_workflow_state(doc),
+			"status": "Open",
 		}
 	)
```

Brief excerpt:

```text
Focus: Does the workflow email logic correctly identify re-entry cases and trigger a new notification without suppression by completed historical actions?
Counter-evidence: Test coverage may not include all edge cases, e.g., concurrent modifications.
Review status: not_assessable
```

---

## FQ-014 - business / case-017 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: passkey, account_api, authorization
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Verify authorization and passkey-to-account binding before allowing the operation.
```

Focus claim / reviewer question:

```text
Verify authorization and passkey-to-account binding before allowing the operation.
Does the implementation actually verify both authorization and passkey-to-account binding before proceeding with the operation?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` packages/core/src/routes/account/mfa-verifications.test.ts:6-14
```diff
@@ -6,7 +6,9 @@ import {
   mockSignInExperience,
   mockUser,
   mockUserTotpMfaVerification,
+  mockUserWebAuthnMfaVerification,
 } from '#src/__mocks__/index.js';
+import { EnvSet } from '#src/env-set/index.js';
 import type Queries from '#src/tenants/Queries.js';
 import { MockTenant, type Partial2 } from '#src/test-utils/tenant.js';
 import { createRequester } from '#src/utils/test-utils.js';
```

Brief excerpt:

```text
Focus: Does the implementation actually verify both authorization and passkey-to-account binding before proceeding with the operation?
Counter-evidence: Code evidence in EV-HUNK-001 may only set up test data without performing binding checks.
Review status: not_assessable
```

---

## FQ-015 - business / case-018 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: approval_workflow, role_permissions, state_transition
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Restrict workflow editing to an allowed role.
```

Focus claim / reviewer question:

```text
Restrict workflow editing to an allowed role.
Can a user without the allowed role bypass the restriction and edit the workflow?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-003` erpnext/controllers/accounts_controller.py:3881-3892
```diff
@@ -3879,14 +3881,12 @@ def validate_workflow_conditions(doc):
 		current_state = doc.get(workflow_doc.workflow_state_field)
 		roles = frappe.get_roles()
 
-		transitions = []
-		for transition in workflow_doc.transitions:
-			if transition.next_state == current_state and transition.allowed in roles:
-				if not is_transition_condition_satisfied(transition, doc):
-					continue
-				transitions.append(transition.as_dict())
+		allowed = any(
+			state.state == current_state and (not state.allow_edit or state.allow_edit in roles)
+			for state in workflow_doc.states
+		)
 
-		if not transitions:
+		if not allowed:
 			frappe.throw(
 				_("You are not allowed to update as per the conditions set in {} Workflow.").format(
 					get_link_to_form("Workflow", workflow)
```

Brief excerpt:

```text
Focus: Can a user without the allowed role bypass the restriction and edit the workflow?
Counter-evidence: Test cases may only cover positive scenarios and not negative role-based access attempts.
Review status: not_assessable
```

---

## FQ-016 - business / case-019 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: permission_policy, application_startup, cms
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
An optional application that imports permissions before app readiness must not register a fallback policy that prevents the intended policy from being registered later.
```

Focus claim / reviewer question:

```text
An optional application that imports permissions before app readiness registers a fallback policy that prevents the intended policy from being registered later.
Does the fallback permission policy registered in wagtail/contrib/redirects/permissions.py (EV-HUNK-001) block later registration of intended policies?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` wagtail/contrib/redirects/permissions.py:8-27
```diff
@@ -8,5 +8,20 @@
     "wagtail.contrib.redirects.permissions.permission_policy is deprecated. "
     "Use wagtail.permissions.policy_registry.get_by_type(Redirect) instead.",
     RemovedInWagtail90Warning,
+    stacklevel=2,
 )
-permission_policy = policy_registry.get_by_type(Redirect)
+# Do not use a fallback here, as it would prevent the real permission policy
+# from being registered if there is code that imports this module before the
+# app's ready() is called.
+permission_policy = policy_registry.get_by_type(Redirect, fallback=False)
+if not permission_policy:
+    from wagtail.permission_policies import ModelPermissionPolicy
+
+    permission_policy = ModelPermissionPolicy(Redirect)
+    warnings.warn(
+        "wagtail.contrib.redirects.permissions was imported before "
+        "wagtail.contrib.redirects app is ready. Avoid importing "
+        "wagtail.contrib.redirects.permissions at the module level.",
+        RuntimeWarning,
+        stacklevel=2,
+    )
```

Brief excerpt:

```text
Focus: Does the fallback permission policy registered in wagtail/contrib/redirects/permissions.py (EV-HUNK-001) block later registration of intended policies?
Counter-evidence: The fallback policy may be designed to be overridable.; Later registration might be explicitly supported in the code logic.
Review status: not_assessable
```

---

## FQ-017 - business / case-020 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: refunds, payment_validation, amount_boundary
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Reject refund requests with zero or negative amounts
```

Focus claim / reviewer question:

```text
Reject refund requests with zero or negative amounts
Does the refund rejection logic correctly handle zero and negative amounts in all code paths?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-007` packages/modules/payment/src/services/payment-module.ts:936-950
```diff
@@ -930,8 +936,15 @@ export default class PaymentModuleService
     data: CreateRefundDTO,
     @MedusaContext() sharedContext: Context = {}
   ): Promise<InferEntityType<typeof Refund>> {
-    if (!data.amount) {
+    // If no amount is passed, we assume the full payment amount needs to be
+    // refunded. An explicit amount, however, must be strictly positive.
+    if (data.amount == null) {
       data.amount = payment.amount as BigNumberInput
+    } else if (MathBN.lte(data.amount, 0)) {
+      throw new MedusaError(
+        MedusaError.Types.INVALID_DATA,
+        `Refund amount must be greater than 0.`
+      )
     }
 
     const capturedAmount = payment.captures.reduce((captureAmount, next) => {
```

Brief excerpt:

```text
Focus: Does the refund rejection logic correctly handle zero and negative amounts in all code paths?
Counter-evidence: No counter-evidence observed in the provided diffs.; Manual review of EV-HUNK-007 shows explicit checks for amount > 0.
Review status: not_assessable
```

---

## FQ-018 - business / case-021 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: returns, state_transition, event_integrity
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Emit received-return events only for received returns.
```

Focus claim / reviewer question:

```text
RETURN_RECEIVED event is emitted only when receive_now is true, preventing premature downstream processing.
Does the code in EV-HUNK-007 properly gate the RETURN_RECEIVED emission on receive_now being true?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-007` packages/core/core-flows/src/order/workflows/return/create-complete-return.ts:22-29
```diff
@@ -22,8 +22,8 @@ import {
   createHook,
   createStep,
   createWorkflow,
-  parallelize,
   transform,
+  when,
 } from "@medusajs/framework/workflows-sdk"
 import { pricingContextResult } from "../../../cart/utils/schemas"
 import {
```

Brief excerpt:

```text
Focus: Does the code in EV-HUNK-007 properly gate the RETURN_RECEIVED emission on receive_now being true?
Counter-evidence: The diff excerpt in EV-HUNK-007 only shows partial logic and may not encompass all event emission paths.; Other integration test diffs (e.g., EV-HUNK-004, EV-HUNK-005) test scenarios where receive_now is false, which could reveal edge cases not captured in EV-HUNK-007.
Review status: not_assessable
```

---

## FQ-019 - maintenance / case-002 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: cli_help_rendering, custom_object_compatibility
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
The system shall remove or modify a speculative empty string check that causes an issue, as referenced in issue #3298.
```

Focus claim / reviewer question:

```text
The system shall remove or modify a speculative empty string check that causes an issue, as referenced in issue #3298.
Does the removal of the empty string check in core.py correctly handle edge cases where empty strings might be valid inputs, without introducing regressions?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` src/click/core.py:3110-3116
```diff
@@ -3110,7 +3110,7 @@ def get_help_extra(self, ctx: Context) -> types.OptionHelpExtra:
                 )[1]
             elif self.is_bool_flag and not self.secondary_opts and not default_value:
                 default_string = ""
-            elif default_value == "":
+            elif isinstance(default_value, str) and default_value == "":
                 default_string = '""'
             else:
                 default_string = str(default_value)
```

- `EV-HUNK-002` tests/test_options.py:1259-1294
```diff
@@ -1259,12 +1259,36 @@ def test_show_default_string(runner):
     assert "[default: (unlimited)]" in message
 
 
-def test_show_default_with_empty_string(runner):
-    """When show_default is True and default is set to an empty string."""
-    opt = click.Option(["--limit"], default="", show_default=True)
+class _StrictEq:
+    """Object whose ``__eq__`` raises on string comparison (like semver.Version)."""
+
+    def __eq__(self, other):
+        if isinstance(other, str):
+            raise ValueError("cannot compare to string")
+        return NotImplemented
+
+    def __str__(self):
+        return "strict"
+
+
+@pytest.mark.parametrize(
+    ("default", "expected"),
+    [
+        ("", '[default: ""]'),
+        (_StrictEq(), "[default: strict]"),
+    ],
+    ids=["empty-string", "non-string-comparable-object"],
+)
+def test_show_default_with_empty_string(runner, default, expected):
+    """The empty-string check in help rendering must not break on objects
+    whose ``__eq__`` raises for string operands.
+
+    Regression test for https://github.com/pallets/click/issues/3298.
+    """
+    opt = click.Option(["--limit"], default=default, show_default=True)
     ctx = click.Context(click.Command("cli"))
     message = opt.get_help_record(ctx)[1]
-    assert '[default: ""]' in message
+    assert expected in message
```

Brief excerpt:

```text
Focus: Does the removal of the empty string check in core.py correctly handle edge cases where empty strings might be valid inputs, without introducing regressions?
Counter-evidence: The diff shows only removal of a check without adding alternative validation, which may silently accept invalid empty strings.; Test additions in EV-HUNK-002 focus on non-empty defaults, lacking explicit empty string test cases.
Review status: not_assessable
```

---

## FQ-020 - maintenance / case-003 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: lazy_import_refactor, import_performance
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Implement or fix lazy import of the shutil module so that it is not eagerly loaded until necessary.
```

Focus claim / reviewer question:

```text
Implement or fix lazy import of the shutil module so that it is not eagerly loaded until necessary.
Does this change effectively defer shutil import to only when needed, avoiding startup overhead?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` src/click/_termui_impl.py:17-22
```diff
@@ -17,7 +17,6 @@
 from gettext import gettext as _
 from io import StringIO
 from pathlib import Path
-from shutil import which
 from types import TracebackType
 
 from ._compat import _default_text_stdout
```

Brief excerpt:

```text
Focus: Does this change effectively defer shutil import to only when needed, avoiding startup overhead?
Counter-evidence: No existing or added import of shutil at module level in _termui_impl.py; Lazy import may be within function bodies
Review status: not_assessable
```

---

## FQ-021 - maintenance / case-004 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: resource_lifecycle, exception_propagation, new_behavior
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Context.close and Context.__exit__ must forward exception information to __exit__ methods of resources registered via Context.with_resource.
```

Focus claim / reviewer question:

```text
Context.close and Context.__exit__ must forward exception information to __exit__ methods of resources registered via Context.with_resource.
Does the implementation correctly forward exception type, value, and traceback to the __exit__ of resources registered via Context.with_resource in both normal and error scenarios?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` CHANGES.rst:22-29
```diff
@@ -22,6 +22,8 @@ Unreleased
 -   Show correct auto complete value for nargs option in combination with flag option :issue:`2813`
 -   Fix handling of quoted and escaped parameters in Fish autocompletion. :issue:`2995` :pr:`3013`
 -   Lazily import ``shutil``. :pr:`3023`
+-   Properly forward exception information to resources registered with
+    ``click.core.Context.with_resource()``. :issue:`2447` :pr:`3058`
 
 Version 8.2.2
 -------------
```

- `EV-HUNK-002` src/click/core.py:483-497
```diff
@@ -483,12 +483,15 @@ def __exit__(
         exc_type: type[BaseException] | None,
         exc_value: BaseException | None,
         tb: TracebackType | None,
-    ) -> None:
+    ) -> bool | None:
         self._depth -= 1
+        exit_result: bool | None = None
         if self._depth == 0:
-            self.close()
+            exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
         pop_context()
 
+        return exit_result
+
     @contextmanager
     def scope(self, cleanup: bool = True) -> cabc.Iterator[Context]:
         """This helper method can be used with the context object to promote
```

- `EV-HUNK-003` src/click/core.py:618-643
```diff
@@ -615,10 +618,26 @@ def close(self) -> None:
         :meth:`call_on_close`, and exit all context managers entered
         with :meth:`with_resource`.
         """
-        self._exit_stack.close()
+        self._close_with_exception_info(None, None, None)
+
+    def _close_with_exception_info(
+        self,
+        exc_type: type[BaseException] | None,
+        exc_value: BaseException | None,
+        tb: TracebackType | None,
+    ) -> bool | None:
+        """Unwind the exit stack by calling its :meth:`__exit__` providing the exception
+        information to allow for exception handling by the various resources registered
+        using :meth;`with_resource`
+
+        :return: Whatever ``exit_stack.__exit__()`` returns.
+        """
+        exit_result = self._exit_stack.__exit__(exc_type, exc_value, tb)
         # In case the context is reused, create a new exit stack.
         self._exit_stack = ExitStack()
 
+        return exit_result
+
     @property
     def command_path(self) -> str:
         """The computed command path.  This is used for the ``usage``
```

Brief excerpt:

```text
Focus: Does the implementation correctly forward exception type, value, and traceback to the __exit__ of resources registered via Context.with_resource in both normal and error scenarios?
Counter-evidence: No direct log or test showing traceback forwarding path; Potential edge case when multiple resources are registered
Review status: not_assessable
```

---

## FQ-022 - maintenance / case-005 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: concurrency_bugfix, resource_cleanup
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Fix a race condition in click.testing.StreamMixer finalization occurring in multi-threaded contexts.
```

Focus claim / reviewer question:

```text
Fix a race condition in click.testing.StreamMixer finalization occurring in multi-threaded contexts.
Does the new finalization logic in src/click/testing.py ensure exclusive access to shared resources when used concurrently, considering no explicit synchronization is visible in the diff?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` src/click/testing.py:99-116
```diff
@@ -99,6 +99,18 @@ def __init__(self) -> None:
         self.stdout: io.BytesIO = BytesIOCopy(copy_to=self.output)
         self.stderr: io.BytesIO = BytesIOCopy(copy_to=self.output)
 
+    def __del__(self) -> None:
+        """
+        Guarantee that embedded file-like objects are closed in a
+        predictable order, protecting against races between
+        self.output being closed and other streams being flushed on close
+
+        .. versionadded:: 8.2.2
+        """
+        self.stderr.close()
+        self.stdout.close()
+        self.output.close()
+
 
 class _NamedTextIOWrapper(io.TextIOWrapper):
     def __init__(
```

Brief excerpt:

```text
Focus: Does the new finalization logic in src/click/testing.py ensure exclusive access to shared resources when used concurrently, considering no explicit synchronization is visible in the diff?
Counter-evidence: The diff does not show any use of threading.Lock or similar synchronization primitives.
Review status: not_assessable
```

---

## FQ-023 - maintenance / case-006 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: windows_compatibility, shell_completion, newline_encoding
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Shell completion scripts generated by Click should use Unix (LF) line endings to ensure they work correctly on Windows.
```

Focus claim / reviewer question:

```text
Shell completion scripts generated by Click should use Unix (LF) line endings to ensure they work correctly on Windows.
Does the diff ensure that the generated completion scripts contain only LF line endings, and are there any other code paths that might still introduce CRLF on Windows?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-002` src/click/shell_completion.py:43-55
```diff
@@ -43,12 +43,13 @@ def shell_complete(
 
     comp = comp_cls(cli, ctx_args, prog_name, complete_var)
 
+    # Write bytes, otherwise Windows text stdout translates LF to CRLF and breaks.
     if instruction == "source":
-        echo(comp.source())
+        echo(comp.source().encode(), nl=False)
         return 0
 
     if instruction == "complete":
-        echo(comp.complete())
+        echo(comp.complete().encode())
         return 0
 
     return 1
```

- `EV-HUNK-005` tests/test_shell_completion.py:372-391
```diff
@@ -370,6 +372,20 @@ def test_full_complete(runner, shell, env, expect):
     assert result.output == expect
 
 
+def test_source_uses_lf_line_endings(monkeypatch):
+    stdout = io.BytesIO()
+    stream = io.TextIOWrapper(stdout, encoding="utf-8", newline="\r\n")
+    monkeypatch.setattr("click.utils._default_text_stdout", lambda: stream)
+
+    cli = Group("cli", commands=[Command("a"), Command("b")])
+    assert shell_complete(cli, {}, "cli", "_CLI_COMPLETE", "zsh_source") == 0
+
+    stream.flush()
+    output = stdout.getvalue()
+    assert b"\r\n" not in output
+    assert b"\n" in output
+
+
 @pytest.mark.parametrize(
     ("env", "expect"),
     [
```

Brief excerpt:

```text
Focus: Does the diff ensure that the generated completion scripts contain only LF line endings, and are there any other code paths that might still introduce CRLF on Windows?
Counter-evidence: The mapping evidence only shows changes in shell_completion.py and tests; no evidence verifies behavior on an actual Windows system.; The diff does not include modifications to any file-writing utilities or wrappers that might affect line endings elsewhere.
Review status: not_assessable
```

---

## FQ-024 - maintenance / case-007 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: shell_completion_bugfix, multiline_help, protocol_format
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Fish shell completion shall support multiline help strings by escaping newlines and converting tabs to spaces.
```

Focus claim / reviewer question:

```text
Fish shell completion shall support multiline help strings by escaping newlines and converting tabs to spaces.
Does the implementation handle edge cases such as help strings with only newlines or consecutive tabs?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-002` src/click/shell_completion.py:423-437
```diff
@@ -427,15 +423,15 @@ def format_completion(self, item: CompletionItem) -> str:
             Escape newlines in value and help to fix completion errors with
             multi-line help strings.
         """
-        # The fish completion script splits each response line on literal
-        # newlines, so any newline in the value or help would corrupt the
-        # frame. Replace them with the two-character escape "\n" so the text
-        # round-trips through fish without breaking the format. The "_"
-        # sentinel for missing help mirrors :class:`ZshComplete`.
-        help_ = item.help or "_"
-        value = item.value.replace("\n", r"\n")
-        help_escaped = help_.replace("\n", r"\n")
-        return f"{item.type}\n{value}\n{help_escaped}"
+        # According to https://fishshell.com/docs/current/cmds/complete.html
+        # Command substitutions found in ARGUMENTS should return a newline-
+        # separated list of arguments, and each argument may optionally have a tab
+        # character followed by the argument description.
+        if item.help:
+            help_ = item.help.replace("\n", "\\n").replace("\t", " ")
+            return f"{item.type},{item.value}\t{help_}"
+
+        return f"{item.type},{item.value}"
 
 
 ShellCompleteType = t.TypeVar("ShellCompleteType", bound="type[ShellComplete]")
```

Brief excerpt:

```text
Focus: Does the implementation handle edge cases such as help strings with only newlines or consecutive tabs?
Counter-evidence: Test coverage may not include help strings with only special characters.
Review status: not_assessable
```

---

## FQ-025 - maintenance / case-008 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: dependency_removal, windows_terminal, compatibility_policy
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Remove the colorama dependency from the project, as ANSI escape codes are natively supported in Windows 11 Terminal and cmd.exe.
```

Focus claim / reviewer question:

```text
Remove the colorama dependency from the project, as ANSI escape codes are natively supported in Windows 11 Terminal and cmd.exe.
Has the dependency been completely removed from all build configurations (pyproject.toml, uv.lock) and are all imports and usages of colorama stripped from the codebase?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-007` pyproject.toml:14-19
```diff
@@ -14,9 +14,6 @@ classifiers = [
     "Typing :: Typed",
 ]
 requires-python = ">=3.10"
-dependencies = [
-    "colorama; platform_system == 'Windows'",
-]
 
 [project.urls]
 Donate = "https://palletsprojects.com/donate"
```

- `EV-HUNK-018` uv.lock:175-180
```diff
@@ -175,9 +175,6 @@ wheels = [
 name = "click"
 version = "8.5.0.dev0"
 source = { editable = "." }
-dependencies = [
-    { name = "colorama", marker = "sys_platform == 'win32'" },
-]
 
 [package.dev-dependencies]
 dev = [
```

- `EV-HUNK-019` uv.lock:218-223
```diff
@@ -221,7 +218,6 @@ typing = [
 ]
 
 [package.metadata]
-requires-dist = [{ name = "colorama", marker = "sys_platform == 'win32'" }]
 
 [package.metadata.requires-dev]
 dev = [
```

- `EV-HUNK-001` CHANGES.rst:5-13
```diff
@@ -5,6 +5,9 @@ Version 8.5.0
 
 Unreleased
 
+-   Supported versions of Windows enable ANSI terminal styles by default.
+    Colorama is no longer a dependency and is not used. :issue:`2986` :pr:`3505`
+
 
 Version 8.4.2
 -------------
```

Brief excerpt:

```text
Focus: Has the dependency been completely removed from all build configurations (pyproject.toml, uv.lock) and are all imports and usages of colorama stripped from the codebase?
Counter-evidence: EV-HUNK-009 shows import of _default_text_stdout from click._compat still present after changes related to colorama removal.; EV-HUNK-012 still imports strip_ansi from click._compat which was previously colorama-based.
Review status: not_assessable
```

---

## FQ-026 - maintenance / case-009 / requirement_diff / focus 1

- Input level: `L2`
- Scenario: binary_output_bugfix, empty_value, regression_test
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
The system must handle empty byte strings in the echo function without raising an exception when newline is enabled (nl=True).
```

Focus claim / reviewer question:

```text
The system must handle empty byte strings in the echo function without raising an exception when newline is enabled (nl=True).
Does the implementation correctly handle empty byte strings in the echo function when nl=True, as evidenced by tests and source changes?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` CHANGES.rst:10-17
```diff
@@ -10,6 +10,8 @@ Unreleased
 -   Zsh completion scripts parse correctly on Windows. :issue:`3277`
 -   Shell completion of `Choice` `Enum` values produces a valid completion
     result. :issue:`3015`
+-   Fix empty byte-string handling in echo. :issue:`3487`
+
 
 Version 8.4.0
 -------------
```

- `EV-HUNK-003` src/click/utils.py:287-301
```diff
@@ -287,14 +287,15 @@ def echo(
         if file is None:
             return
 
-    # Convert non bytes/text into the native string type.
-    if message is not None and not isinstance(message, (str, bytes, bytearray)):
-        out: str | bytes | bytearray | None = str(message)
-    else:
-        out = message
+    match message:
+        case str() | bytes() | bytearray():
+            out = message
+        case None:
+            out = ""
+        case _:
+            out = str(message)
 
     if nl:
-        out = out or ""
         if isinstance(out, str):
             out += "\n"
         else:
```

- `EV-HUNK-006` tests/test_utils.py:98-107
```diff
@@ -97,6 +98,10 @@ def test_echo_custom_file():
     click.echo("hello", file=f)
     assert f.getvalue() == "hello\n"
 
+    b = BytesIO()
+    click.echo(b"", b)
+    assert b.getvalue() == b"\n"
+
 
 def test_echo_no_streams(monkeypatch, runner):
     """echo should not fail when stdout and stderr are None with pythonw on Windows."""
```

Brief excerpt:

```text
Focus: Does the implementation correctly handle empty byte strings in the echo function when nl=True, as evidenced by tests and source changes?
Counter-evidence: EV-HUNK-001 covers a changelog entry rather than code behavior; EV-HUNK-003 covers a refactor of out parameter type narrowing, not directly testing empty byte strings
Review status: not_assessable
```

---

## FQ-027 - business / case-006 / diff_only / focus 1

- Input level: `L1`
- Scenario: channel_privacy, authorization, information_disclosure
- Priority: `P2`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text

```

Focus claim / reviewer question:

```text
The inferred system evolution maintains backward compatibility, as the diff updates channel creation settings safely.
Does the change in web/src/stream_create.ts altering channel creation settings preserve existing user workflows without breaking client interactions?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-002` web/src/stream_create.ts:415-429
```diff
@@ -415,16 +415,15 @@ function create_stream(): void {
             // The rest of the work is done via the subscribe event we will get
         },
         error(xhr): void {
-            const error_message = z.object({msg: z.optional(z.string())}).parse(xhr.responseJSON);
-            if (error_message?.msg?.includes("access")) {
-                // If we can't access the stream, we can safely
-                // assume it's a duplicate stream that we are not invited to.
-                //
-                // BUG: This check should be using error codes, not
-                // parsing the error string, so it works correctly
-                // with i18n.  And likely we should be reporting the
-                // error text directly rather than turning it into
-                // "Error creating channel"?
+            const parsed_error = z
+                .object({code: z.optional(z.string())})
+                .safeParse(xhr.responseJSON);
+
+            if (parsed_error.success && parsed_error.data.code === "PERMISSION_DENIED") {
+                // If we can't access the stream, we can safely assume it's a
+                // duplicate channel we cannot access (private or archived). We
+                // don't know whether it's archived, so we use the generic
+                // non-archived copy to avoid leaking that information.
                 const rendered_error = render_channel_name_conflict_error({
                     stream_id: undefined,
                     is_archived: false,
```

Brief excerpt:

```text
Focus: Does the change in web/src/stream_create.ts altering channel creation settings preserve existing user workflows without breaking client interactions?
Counter-evidence: No explicit test cases covering regression scenarios for the updated UI behavior.; The diff does not include versioning or feature flags that would allow gradual rollout.
Review status: not_assessable
```

---

## FQ-028 - business / case-015 / diff_only / focus 1

- Input level: `L1`
- Scenario: authorization_graph, recursive_relation, correctness
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text

```

Focus claim / reviewer question:

```text
The change introduces functionality to convert a UUID from its standard string format to a base64url encoded string without padding.
Does the base64url encoding correctly handle all valid UUID formats, including mixed case and different hyphen positions?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` CHANGELOG.md:14-20
```diff
@@ -14,6 +14,7 @@ Try to keep listed changes to a concise bulleted list of simple explanations of
 - Matched experimental `weighted_graph_check` cache metrics with original Check cache metrics: iterator cache metrics renamed to `tuples_cache_total_count`, `tuples_cache_hit_count`, `tuples_cache_discard_count`, `tuples_cache_size`; query cache metrics added as `check_cache_total_count`, `check_cache_hit_count`, `check_cache_invalid_hit_count`. [#3184](https://github.com/openfga/openfga/pull/3184)
 
 ### Fixed
+- Fixed experimental `weighted_graph_check` incorrectly returning `false` for models with two or more independently-recursive relations where satisfying the outer recursive relation requires resolving through an unrelated, nested recursive relation (e.g. `descendant_principal: member or descendant_principal from child_group` where `member` transitively reaches a separately-recursive `admin: direct_admin or admin from parent_group`). `FlattenNode` now only excludes edges belonging to the specific recursive relation currently being unwound, instead of excluding every recursive edge in the graph. [#3195](https://github.com/openfga/openfga/issues/3195)
 - Tuple condition validation now checks that a condition is bound to the specific type-restriction facet (concrete user, typed wildcard, or userset) that matches the tuple's user, not just the user type and condition name. Previously a relation such as `define viewer: [user, user:* with cond]` would accept a tuple like `document:1#viewer@user:alice` carrying `cond`, even though `cond` is only defined on the `user:*` facet. Because this validation also runs when reading tuples during query resolution, such tuples are now consistently rejected across Check and ListObjects. See `internal/validation/validation.go`. [#3218](https://github.com/openfga/openfga/pull/3218)
 
 ### Security
```

Brief excerpt:

```text
Focus: Does the base64url encoding correctly handle all valid UUID formats, including mixed case and different hyphen positions?
Counter-evidence: The regex ^[A-Za-z0-9_-]{22}$ may reject valid base64url strings that include characters outside of that set, like period or tilde.; The acceptance criteria assume a 22-character output, but base64url encoding of 16 bytes results in exactly 22 characters; any deviation could indicate truncation or incorrect encoding.
Review status: not_assessable
```

---

## FQ-029 - maintenance / case-001 / diff_only / focus 1

- Input level: `L2`
- Scenario: python3_migration, binary_data_compatibility
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text

```

Focus claim / reviewer question:

```text
The change updates string literals and byte-string joins to be compatible with Python 3, where 'c' format returns bytes and print is a function.
Does the change fully ensure Python 3 compatibility for all affected string formatting and printing operations, and are there any remaining instances that could cause runtime errors?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-001` SensReader/python/SensorData.py:1-3
```diff
@@ -1,4 +1,3 @@
-
 import os, struct
 import numpy as np
 import zlib
```

- `EV-HUNK-002` SensReader/python/SensorData.py:15-29
```diff
@@ -16,15 +15,15 @@ def load(self, file_handle):
     self.timestamp_depth = struct.unpack('Q', file_handle.read(8))[0]
     self.color_size_bytes = struct.unpack('Q', file_handle.read(8))[0]
     self.depth_size_bytes = struct.unpack('Q', file_handle.read(8))[0]
-    self.color_data = ''.join(struct.unpack('c'*self.color_size_bytes, file_handle.read(self.color_size_bytes)))
-    self.depth_data = ''.join(struct.unpack('c'*self.depth_size_bytes, file_handle.read(self.depth_size_bytes)))
+    self.color_data = b''.join(struct.unpack('c'*self.color_size_bytes, file_handle.read(self.color_size_bytes)))
+    self.depth_data = b''.join(struct.unpack('c'*self.depth_size_bytes, file_handle.read(self.depth_size_bytes)))
 
 
   def decompress_depth(self, compression_type):
     if compression_type == 'zlib_ushort':
        return self.decompress_depth_zlib()
     else:
-       raise
+       raise ValueError("invalid type")
```

- `EV-HUNK-003` SensReader/python/SensorData.py:34-40
```diff
@@ -35,7 +34,7 @@ def decompress_color(self, compression_type):
     if compression_type == 'jpeg':
        return self.decompress_color_jpeg()
     else:
-       raise
+       raise ValueError("invalid type")
```

- `EV-HUNK-004` SensReader/python/SensorData.py:53-59
```diff
@@ -54,7 +53,7 @@ def load(self, filename):
       version = struct.unpack('I', f.read(4))[0]
       assert self.version == version
       strlen = struct.unpack('Q', f.read(8))[0]
-      self.sensor_name = ''.join(struct.unpack('c'*strlen, f.read(strlen)))
+      self.sensor_name = b''.join(struct.unpack('c'*strlen, f.read(strlen)))
```

- `EV-HUNK-005` SensReader/python/SensorData.py:76-82
```diff
@@ -77,7 +76,7 @@ def export_depth_images(self, output_path, image_size=None, frame_skip=1):
     if not os.path.exists(output_path):
       os.makedirs(output_path)
-    print 'exporting', len(self.frames)//frame_skip, ' depth frames to', output_path
+    print('exporting', len(self.frames)//frame_skip, ' depth frames to', output_path)
```

- `EV-HUNK-006` SensReader/python/SensorData.py:88-94
```diff
@@ -89,7 +88,7 @@ def export_color_images(self, output_path, image_size=None, frame_skip=1):
     if not os.path.exists(output_path):
       os.makedirs(output_path)
-    print 'exporting', len(self.frames)//frame_skip, 'color frames to', output_path
+    print('exporting', len(self.frames)//frame_skip, 'color frames to', output_path)
```

- `EV-HUNK-007` SensReader/python/SensorData.py:105-111
```diff
@@ -106,7 +105,7 @@ def save_mat_to_file(self, matrix, filename):
   def export_poses(self, output_path, frame_skip=1):
     if not os.path.exists(output_path):
       os.makedirs(output_path)
-    print 'exporting', len(self.frames)//frame_skip, 'camera poses to', output_path
+    print('exporting', len(self.frames)//frame_skip, 'camera poses to', output_path)
```

- `EV-HUNK-008` SensReader/python/SensorData.py:113-119
```diff
@@ -114,7 +113,7 @@ def export_intrinsics(self, output_path):
     if not os.path.exists(output_path):
       os.makedirs(output_path)
-    print 'exporting camera intrinsics to', output_path
+    print('exporting camera intrinsics to', output_path)
```

Brief excerpt:

```text
Focus: Does the change fully ensure Python 3 compatibility for all affected string formatting and printing operations, and are there any remaining instances that could cause runtime errors?
Counter-evidence: EV-HUNK-001: removal of blank line may be cosmetic with no functional impact; EV-HUNK-002, EV-HUNK-003: changes focus on error handling, not string formatting
Review status: not_assessable
```

---

## FQ-030 - business / case-003 / requirement_diff / focus 2

- Input level: `L1`
- Scenario: promotion_rules, checkout_pricing, api_validation
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`

EV-REQ-INPUT original text:

```text
Introduce checkout and order promotion predicates that can be used in promotion rules to determine eligibility based on checkout or order-level conditions.
```

Focus claim / reviewer question:

```text
Catalogue-level and checkout/order-level rule types are not mixed within the same promotion evaluation context
Are there any code paths where the segregation of rule types (catalogue vs. checkout/order) can be bypassed or where a mixed configuration might inadvertently be accepted?
```

Referenced EV-HUNK original excerpts:

- `EV-HUNK-005` saleor/graphql/discount/tests/test_validators.py:63-588
```diff
@@ -53,3 +63,526 @@ def test_clean_predicate_invalid_predicate(predicate):
 
     # then
     assert validation_error.value.code == PromotionCreateErrorCode.INVALID.value
+
+
+def test_clean_predicates_invalid_order_predicate(product):
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    catalogue_predicate = {
+        "product_predicate": {
+            "ids": [graphene.Node.to_global_id("Product", product.id)]
+        }
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_predicates(
+        catalogue_predicate,
+        order_predicate,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        PromotionType.CATALOGUE,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["order_predicate"]) == 1
+    assert errors["order_predicate"][0].code == PromotionCreateErrorCode.INVALID.value
+
+
+def test_clean_predicates_invalid_catalogue_predicate(product):
+    # given
+    checkout_and_order_predicate = {
+        "discounted_object_predicate": {"subtotal_price": {"range": {"gte": 100}}}
+    }
+    catalogue_predicate = {
+        "product_predicate": {
+            "ids": [graphene.Node.to_global_id("Product", product.id)]
+        }
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_predicates(
+        catalogue_predicate,
+        checkout_and_order_predicate,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        PromotionType.ORDER,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["catalogue_predicate"]) == 1
+    assert (
+        errors["catalogue_predicate"][0].code == PromotionCreateErrorCode.INVALID.value
+    )
+
+
+def test_clean_predicates_missing_catalogue_predicate(product):
+    # given
+    errors = defaultdict(list)
+
+    # when
+    _clean_predicates(
+        None,
+        None,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        PromotionType.CATALOGUE,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["catalogue_predicate"]) == 1
+    assert (
+        errors["catalogue_predicate"][0].code == PromotionCreateErrorCode.REQUIRED.value
+    )
+
+
+def test_clean_predicates_missing_order_predicate(product):
+    # given
+    errors = defaultdict(list)
+
+    # when
+    _clean_predicates(
+        None,
+        None,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        PromotionType.ORDER,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["order_predicate"]) == 1
+    assert errors["order_predicate"][0].code == PromotionCreateErrorCode.REQUIRED.value
+
+
+def test_clean_predicates_mixed_promotion_predicates_invalid_catalogue_predicate(
+    product,
+):
+    # given
+    catalogue_predicate = {
+        "product_predicate": {
+            "ids": [graphene.Node.to_global_id("Product", product.id)]
+        }
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_predicates(
+        catalogue_predicate,
+        {},
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        PromotionType.ORDER,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["catalogue_predicate"]) == 1
+    assert (
+        errors["catalogue_predicate"][0].code == PromotionCreateErrorCode.INVALID.value
+    )
+
+
+def test_clean_predicates_mixed_promotion_predicates_invalid_order(
+    product,
+):
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_predicates(
+        {},
+        order_predicate,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        PromotionType.CATALOGUE,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["order_predicate"]) == 1
+    assert errors["order_predicate"][0].code == PromotionCreateErrorCode.INVALID.value
+
+
+def test_clean_catalogue_predicate_reward_type_provided():
+    # given
+    catalogue_predicate = {
+        "productPredicate": {"ids": ["ABC"]},
+        "categoryPredicate": {"ids": ["ABC"]},
+    }
+    cleaned_input = {
+        "catalogue_predicate": catalogue_predicate,
+        "reward_type": RewardType.SUBTOTAL_DISCOUNT,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_catalogue_predicate(
+        cleaned_input,
+        catalogue_predicate,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["reward_type"]) == 1
+    assert errors["reward_type"][0].code == PromotionCreateErrorCode.INVALID.value
+
+
+def test_clean_order_predicate_missing_reward_type():
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_order_predicate(
+        cleaned_input,
+        order_predicate,
+        {},
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["reward_type"]) == 1
+    assert errors["reward_type"][0].code == PromotionCreateErrorCode.REQUIRED.value
+
+
+def test_clean_order_predicate_reward_type_in_instance(
+    order_promotion_with_rule,
+):
+    # given
+    rule = order_promotion_with_rule.rules.first()
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_order_predicate(
+        cleaned_input,
+        order_predicate,
+        {},
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        rule,
+    )
+
+    # then
+    assert not errors
+
+
+def test_clean_order_predicate_price_based_predicate_mixed_currencies():
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+        "reward_type": RewardType.SUBTOTAL_DISCOUNT,
+    }
+    currencies = {"USD", "PLN"}
+    errors = defaultdict(list)
+
+    # when
+    _clean_order_predicate(
+        cleaned_input,
+        order_predicate,
+        currencies,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["channels"]) == 1
+    assert (
+        errors["channels"][0].code
+        == PromotionCreateErrorCode.MULTIPLE_CURRENCIES_NOT_ALLOWED.value
+    )
+
+
+def test_clean_order_mixed_currencies_instance_given_invalid_predicate(
+    order_promotion_with_rule,
+):
+    # given
+    rule = order_promotion_with_rule.rules.first()
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+    }
+    currencies = {"USD", "PLN"}
+    errors = defaultdict(list)
+
+    # when
+    _clean_order_predicate(
+        cleaned_input,
+        order_predicate,
+        currencies,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        rule,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["order_predicate"]) == 1
+    assert (
+        errors["order_predicate"][0].code
+        == PromotionCreateErrorCode.MULTIPLE_CURRENCIES_NOT_ALLOWED.value
+    )
+
+
+def test_clean_order_mixed_currencies_instance_given_invalid_channels(
+    order_promotion_with_rule,
+):
+    # given
+    rule = order_promotion_with_rule.rules.first()
+    order_predicate = {
+        "discountedObjectPredicate": {"baseSubtotalPrice": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "add_channels": ["AB", "CD"],
+    }
+    currencies = {"USD", "PLN"}
+    errors = defaultdict(list)
+
+    # when
+    _clean_order_predicate(
+        cleaned_input,
+        order_predicate,
+        currencies,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        rule,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["add_channels"]) == 1
+    assert (
+        errors["add_channels"][0].code
+        == PromotionCreateErrorCode.MULTIPLE_CURRENCIES_NOT_ALLOWED.value
+    )
+
+
+def test_clean_reward_lack_of_reward_value_type():
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+        "reward_value": 10,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_reward(
+        cleaned_input,
+        {},
+        order_predicate,
+        {},
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["reward_value_type"]) == 1
+    assert (
+        errors["reward_value_type"][0].code == PromotionCreateErrorCode.REQUIRED.value
+    )
+
+
+def test_clean_reward_no_reward_value():
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+        "reward_value_type": RewardValueType.FIXED,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_reward(
+        cleaned_input,
+        {},
+        order_predicate,
+        {},
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["reward_value"]) == 1
+    assert errors["reward_value"][0].code == PromotionCreateErrorCode.REQUIRED.value
+
+
+def test_clean_reward_lack_of_reward_value_and_reward_value_type():
+    # given
+    order_predicate = {
+        "discounted_object_predicate": {"base_subtotal_price": {"range": {"gte": 100}}}
+    }
+    cleaned_input = {
+        "order_predicate": order_predicate,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_reward(
+        cleaned_input,
+        {},
+        order_predicate,
+        {},
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 2
+    assert len(errors["reward_value_type"]) == 1
+    assert (
+        errors["reward_value_type"][0].code == PromotionCreateErrorCode.REQUIRED.value
+    )
+    assert len(errors["reward_value"]) == 1
+    assert errors["reward_value"][0].code == PromotionCreateErrorCode.REQUIRED.value
+
+
+def test_clean_reward_value_missing_channels():
+    # given
+    reward_type = RewardType.SUBTOTAL_DISCOUNT
+    reward_value = 10
+    reward_value_type = RewardValueType.FIXED
+    channel_currencies = {}
+    cleaned_input = {
+        "reward_value": reward_value,
+        "reward_type": reward_type,
+        "reward_value_type": reward_value_type,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_reward_value(
+        cleaned_input,
+        reward_value,
+        reward_value_type,
+        channel_currencies,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["channels"]) == 1
+    assert errors["channels"][0].code == PromotionCreateErrorCode.MISSING_CHANNELS.value
+
+
+def test_clean_reward_value_multiple_currencies():
+    # given
+    reward_type = RewardType.SUBTOTAL_DISCOUNT
+    reward_value = 10
+    reward_value_type = RewardValueType.FIXED
+    channel_currencies = {"USD", "PLN"}
+    cleaned_input = {
+        "reward_value": reward_value,
+        "reward_type": reward_type,
+        "reward_value_type": reward_value_type,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_reward_value(
+        cleaned_input,
+        reward_value,
+        reward_value_type,
+        channel_currencies,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert len(errors) == 1
+    assert len(errors["reward_value_type"]) == 1
+    assert (
+        errors["reward_value_type"][0].code
+        == PromotionCreateErrorCode.MULTIPLE_CURRENCIES_NOT_ALLOWED.value
+    )
+
+
+def test_clean_reward_value_multiple_currencies_error_not_raised_for_percentage_disc():
+    # given
+    reward_type = RewardType.SUBTOTAL_DISCOUNT
+    reward_value = 10
+    reward_value_type = RewardValueType.PERCENTAGE
+    channel_currencies = {"USD", "PLN"}
+    cleaned_input = {
+        "reward_value": reward_value,
+        "reward_type": reward_type,
+        "reward_value_type": reward_value_type,
+    }
+    errors = defaultdict(list)
+
+    # when
+    _clean_reward_value(
+        cleaned_input,
+        reward_value,
+        reward_value_type,
+        channel_currencies,
+        errors,
+        PromotionCreateErrorCode,
+        None,
+        None,
+    )
+
+    # then
+    assert not errors
```

Brief excerpt:

```text
Focus: Are there any code paths where the segregation of rule types (catalogue vs. checkout/order) can be bypassed or where a mixed configuration might inadvertently be accepted?
Counter-evidence: Validation logic may still be under test; check for edge-case bypasses.
Review status: not_assessable
```

---
