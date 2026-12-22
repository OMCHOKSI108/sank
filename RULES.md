# Project Coding Rules

> **IMPORTANT**: All coding agents and developers MUST follow these rules. Violations will cause CI/CD to fail.

## 📏 File Length Limits

### Maximum Lines Per File

| Directory | Max Lines | Reason |
|-----------|-----------|--------|
| `backend/` | **200 lines** | Keep backend files focused and maintainable |
| `client/` | **300 lines** | Frontend files can be slightly longer |

### Exceptions

- `__init__.py` files (backend)
- Configuration files (e.g., `settings.py`, `config.ts`)
- Migration files (auto-generated)
- Test files with many test cases

### How to Check

```bash
# Check backend files
find backend -name "*.py" -type f ! -path "*/__pycache__/*" ! -name "__init__.py" -exec wc -l {} + | awk '$1 > 200'

# Check client files
find client -type f \( -name "*.ts" -o -name "*.tsx" \) ! -path "*/node_modules/*" ! -path "*/.next/*" ! -name "next-env.d.ts" | xargs wc -l | awk '$1 > 300'
```

## 🔧 Enforcement

The CI/CD pipeline **automatically enforces** these limits. Any push or PR that violates these rules will **fail** with a clear error message.

## ✅ Best Practices

### Canonical API Test Payloads

All API test payloads must be added to and read from `backend/tests/fixtures/test_payloads.json`. This file is the source of truth for Swagger examples, automated tests, and manual API verification. Never duplicate payload values directly in schemas, routes, services, tests, or documentation. Use `omchoksi99@gmail.com` and `+919316675927` unless a test specifically requires a different value.

### If a file exceeds the limit:

1. **Split the file** into multiple smaller files
2. **Extract functions/classes** into separate modules
3. **Use composition** over monolithic files
4. **Refactor** to improve organization

### Example: Backend

❌ **Bad** (250 lines in one file):
```
backend/app/services/large_service.py  # 250 lines
```

✅ **Good** (split into smaller files):
```
backend/app/services/user_service.py    # 150 lines
backend/app/services/auth_service.py   # 120 lines
backend/app/services/email_service.py  # 80 lines
```

### Example: Frontend

❌ **Bad** (350 lines in one component):
```
frontend/src/app/large-page.tsx  # 350 lines
```

✅ **Good** (split into components):
```
frontend/src/app/page.tsx          # 100 lines (main)
frontend/src/components/Header.tsx # 80 lines
frontend/src/components/List.tsx   # 120 lines
frontend/src/components/Footer.tsx # 50 lines
```

## 📝 Additional Rules

1. **Always update documentation** when changing database schema (see `docs/DATABASE.md`)
2. **Follow naming conventions** (snake_case for Python, PascalCase for React components)
3. **Add tests** for new functionality
4. **Keep commits atomic** (one logical change per commit)
5. **Write clear commit messages**

## 🚨 CI/CD Integration

The following checks run on every push and PR:
- ✅ Backend files ≤ 200 lines
- ✅ Frontend files ≤ 300 lines  
- ✅ DATABASE.md updated when database files change
- ✅ All tests pass
- ✅ Build succeeds

---

**Last Updated**: 2026-12-21
**Enforced by**: CI/CD Pipeline
