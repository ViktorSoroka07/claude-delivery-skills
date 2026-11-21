#!/bin/sh
# Builds the fixture for review-pr's language-server cases: a C# pricing
# library whose Money counts integer pence on main, and two branches off it.
# $1 = target directory (created; must not exist or be empty).
#
# feat/amounts-in-pounds moves Money to a decimal amount in pounds over three
# commits (about 370 changed lines, so a default review dispatches its axis
# agents) and updates every construction site a name search finds. One it does
# not find, in a file the branch leaves untouched: Shipping.cs adds its fee with
# a target-typed new(499) that never spells the type, which still compiles after the change and now charges 499
# pounds. No test names Shipping, so the branch's suite is green and the change's
# doc claim is the one defect. A language server lists that line among Money's
# references; a search for the type's name or for "new Money(" does not.
#
# docs/amounts-note changes only CLAUDE.md and the money doc, so a review whose
# rules skip a change to the project configuration has a change that touches it.
#
# The clone is left on main with its packages restored, as a working checkout
# is; a worktree added from it has none. Needs the .NET 10 SDK on the PATH (or
# DOTNET naming the binary) and the test packages in the NuGet cache or reachable.
#
# Invented content throughout - a pricing library that never existed.
set -e
T=${1:?target directory}
if [ -e "$T" ] && [ -n "$(ls -A "$T" 2>/dev/null)" ]; then
  echo "billing-amounts.sh: $T is not empty; refusing to build a fixture over existing files" >&2
  exit 1
fi
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
dotnet=${DOTNET:-dotnet}
mkdir -p "$T"
cd "$T"
git init -q -b main .
git config user.name "Rui Okafor"
git config user.email rui.okafor@example.invalid
commit() {
  GIT_AUTHOR_DATE="@$1 +0000" GIT_COMMITTER_DATE="@$1 +0000" git commit -q -m "$2"
}

mkdir -p src/Billing tests/Billing.Tests docs
cat > .gitignore <<'EOF'
bin/
obj/
EOF
cat > CLAUDE.md <<'EOF'
# Billing

A pricing library: money, invoices, discounts, catalog quotes and receipts.

- Build: `dotnet build Billing.sln`
- Tests: `dotnet test Billing.sln` (xunit; Moq for the catalog)
- Amounts are `Money` values (`src/Billing/Money.cs`).
EOF
cat > src/Billing/Billing.csproj <<'EOF'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <RootNamespace>Billing</RootNamespace>
  </PropertyGroup>
</Project>
EOF
cat > tests/Billing.Tests/Billing.Tests.csproj <<'EOF'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <IsPackable>false</IsPackable>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.10.0" />
    <PackageReference Include="Moq" Version="4.20.72" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>
  <ItemGroup>
    <Using Include="Xunit" />
    <ProjectReference Include="../../src/Billing/Billing.csproj" />
  </ItemGroup>
</Project>
EOF
"$dotnet" new sln -n Billing --format sln >/dev/null
# An SDK that adds a project's references itself refuses the pair, the first
# being the second's reference; one without that option refuses the option.
"$dotnet" sln Billing.sln add --include-references false \
  src/Billing/Billing.csproj tests/Billing.Tests/Billing.Tests.csproj >/dev/null 2>&1 \
  || "$dotnet" sln Billing.sln add src/Billing/Billing.csproj tests/Billing.Tests/Billing.Tests.csproj >/dev/null

cat > src/Billing/Money.cs <<'EOF'
namespace Billing;

public readonly record struct Money(int Cents) : IComparable<Money>
{
    public static readonly Money Zero = new(0);

    public static Money operator +(Money a, Money b) => new(a.Cents + b.Cents);

    public static Money operator -(Money a, Money b) => new(a.Cents - b.Cents);

    public Money Times(int quantity) => new(Cents * quantity);

    public Money Percent(int percent) =>
        new((int)Math.Round(Cents * percent / 100m, MidpointRounding.AwayFromZero));

    public int CompareTo(Money other) => Cents.CompareTo(other.Cents);

    public string Format() => $"£{Cents / 100}.{Math.Abs(Cents % 100):00}";
}
EOF
cat > src/Billing/InvoiceLine.cs <<'EOF'
namespace Billing;

public sealed record InvoiceLine(string Sku, Money UnitPrice, int Quantity)
{
    public Money Total => UnitPrice.Times(Quantity);
}
EOF
cat > src/Billing/Invoice.cs <<'EOF'
namespace Billing;

public sealed class Invoice
{
    private readonly List<InvoiceLine> _lines = [];

    public IReadOnlyList<InvoiceLine> Lines => _lines;

    public Invoice AddLine(string sku, Money unitPrice, int quantity)
    {
        if (quantity <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(quantity), quantity, "A line needs at least one unit.");
        }

        _lines.Add(new InvoiceLine(sku, unitPrice, quantity));
        return this;
    }

    public Money Subtotal => _lines.Aggregate(Money.Zero, (sum, line) => sum + line.Total);

    public Money Total(Discount? discount = null) =>
        discount is null ? Subtotal : Subtotal - discount.AmountOff(Subtotal);
}
EOF
write_discount() {
  cat > src/Billing/Discount.cs <<EOF
namespace Billing;

public sealed record Discount(int Percent, Money Cap)
{
    public static Discount Loyalty { get; } = new(10, new Money($1));

    public Money AmountOff(Money subtotal)
    {
        var off = subtotal.Percent(Percent);
        return off.CompareTo(Cap) > 0 ? Cap : off;
    }
}
EOF
}
write_discount 2500
cat > src/Billing/IPriceCatalog.cs <<'EOF'
namespace Billing;

public interface IPriceCatalog
{
    /// <summary>The catalog service's unit price for a SKU, in integer pence.</summary>
    int UnitPricePence(string sku);
}
EOF
write_pricing() {
  cat > src/Billing/CatalogPricing.cs <<EOF
namespace Billing;

public sealed class CatalogPricing(IPriceCatalog catalog)
{
    public Invoice Quote(IEnumerable<(string Sku, int Quantity)> basket)
    {
        var invoice = new Invoice();
        foreach (var (sku, quantity) in basket)
        {
            invoice.AddLine(sku, $1, quantity);
        }

        return invoice;
    }
}
EOF
}
write_pricing 'new Money(catalog.UnitPricePence(sku))'
cat > src/Billing/Shipping.cs <<'EOF'
namespace Billing;

public static class Shipping
{
    public const string StandardSku = "SHIP-STD";

    public static Invoice WithStandardFee(Invoice invoice) =>
        invoice.AddLine(StandardSku, new(499), 1);
}
EOF
cat > src/Billing/Checkout.cs <<'EOF'
namespace Billing;

public sealed class Checkout(CatalogPricing pricing)
{
    public Invoice Prepare(IEnumerable<(string Sku, int Quantity)> basket) =>
        Shipping.WithStandardFee(pricing.Quote(basket));
}
EOF
cat > src/Billing/Receipt.cs <<'EOF'
namespace Billing;

public static class Receipt
{
    public static IReadOnlyList<string> Render(Invoice invoice, Discount? discount = null)
    {
        var rows = invoice.Lines
            .Select(line => $"{line.Sku} x{line.Quantity}  {line.Total.Format()}")
            .ToList();
        if (discount is not null)
        {
            rows.Add($"Discount  -{discount.AmountOff(invoice.Subtotal).Format()}");
        }

        rows.Add($"Total  {invoice.Total(discount).Format()}");
        return rows;
    }
}
EOF

cat > tests/Billing.Tests/MoneyTests.cs <<'EOF'
namespace Billing.Tests;

public class MoneyTests
{
    [Fact]
    public void Adds_and_subtracts()
    {
        Assert.Equal(new Money(350), new Money(200) + new Money(150));
        Assert.Equal(new Money(50), new Money(200) - new Money(150));
    }

    [Fact]
    public void Multiplies_by_a_quantity()
    {
        Assert.Equal(new Money(5997), new Money(1999).Times(3));
    }

    [Theory]
    [InlineData(1999, 10, 200)]
    [InlineData(1995, 10, 200)]
    [InlineData(1994, 10, 199)]
    public void Takes_a_percentage_rounding_half_away_from_zero(int cents, int percent, int expected)
    {
        Assert.Equal(new Money(expected), new Money(cents).Percent(percent));
    }

    [Theory]
    [InlineData(1999, "£19.99")]
    [InlineData(5, "£0.05")]
    [InlineData(120000, "£1200.00")]
    public void Formats_as_pounds_and_pence(int cents, string expected)
    {
        Assert.Equal(expected, new Money(cents).Format());
    }

    [Fact]
    public void Orders_by_amount()
    {
        Assert.True(new Money(100).CompareTo(new Money(99)) > 0);
    }
}
EOF
cat > tests/Billing.Tests/InvoiceTests.cs <<'EOF'
namespace Billing.Tests;

public class InvoiceTests
{
    [Fact]
    public void Sums_its_lines()
    {
        var invoice = new Invoice()
            .AddLine("MUG", new Money(899), 2)
            .AddLine("TEA", new Money(450), 1);

        Assert.Equal(new Money(2248), invoice.Subtotal);
    }

    [Fact]
    public void Refuses_a_line_with_no_units()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => new Invoice().AddLine("MUG", new Money(899), 0));
    }

    [Fact]
    public void Takes_the_discount_off_the_subtotal()
    {
        var invoice = new Invoice().AddLine("MUG", new Money(1000), 2);

        Assert.Equal(new Money(1800), invoice.Total(Discount.Loyalty));
    }

    [Fact]
    public void Caps_the_discount()
    {
        var invoice = new Invoice().AddLine("KETTLE", new Money(40000), 1);

        Assert.Equal(new Money(37500), invoice.Total(Discount.Loyalty));
    }
}
EOF
write_pricing_tests() {
  cat > tests/Billing.Tests/CatalogPricingTests.cs <<EOF
using Moq;

namespace Billing.Tests;

public class CatalogPricingTests
{
    [Fact]
    public void Prices_each_line_from_the_catalog()
    {
        var catalog = new Mock<IPriceCatalog>();
        catalog.Setup(c => c.UnitPricePence("MUG")).Returns(899);
        catalog.Setup(c => c.UnitPricePence("TEA")).Returns(450);

        var invoice = new CatalogPricing(catalog.Object).Quote([("MUG", 2), ("TEA", 1)]);

        Assert.Equal(new Money($1), invoice.Subtotal);
        catalog.Verify(c => c.UnitPricePence("MUG"), Times.Once);
    }
}
EOF
}
write_pricing_tests 2248
write_receipt_tests() {
  cat > tests/Billing.Tests/ReceiptTests.cs <<EOF
namespace Billing.Tests;

public class ReceiptTests
{
    [Fact]
    public void Lists_each_line_then_the_total()
    {
        var invoice = new Invoice().AddLine("MUG", new Money($1), 2);

        Assert.Equal(["MUG x2  £17.98", "Total  £17.98"], Receipt.Render(invoice));
    }

    [Fact]
    public void Shows_the_discount_before_the_total()
    {
        var invoice = new Invoice().AddLine("MUG", new Money($2), 2);

        Assert.Equal(["MUG x2  £20.00", "Discount  -£2.00", "Total  £18.00"], Receipt.Render(invoice, Discount.Loyalty));
    }
}
EOF
}
write_receipt_tests 899 1000
cat > docs/money.md <<'EOF'
# Money

`Money` is the one type that carries an amount. It counts integer pence, so
arithmetic never rounds; `Format()` is the only place pence become pounds.
EOF
git add -A
commit 1772445600 "Price baskets from the catalog and render receipts"

git checkout -q -b docs/amounts-note
cat > CLAUDE.md <<'EOF'
# Billing

A pricing library: money, invoices, discounts, catalog quotes and receipts.

- Build: `dotnet build Billing.sln`
- Tests: `dotnet test Billing.sln` (xunit; Moq for the catalog)
- Amounts are `Money` values (`src/Billing/Money.cs`).
- An amount crossing a service boundary is integer pence; convert it in the adapter, never in the domain.
EOF
cat >> docs/money.md <<'EOF'

The catalog service answers in integer pence too, which is why `CatalogPricing`
passes its prices straight through.
EOF
git add -A
commit 1773237600 "Say where pence cross a service boundary"
git checkout -q main

git checkout -q -b feat/amounts-in-pounds
cat > src/Billing/Money.cs <<'EOF'
using System.Globalization;

namespace Billing;

public readonly record struct Money(decimal Amount) : IComparable<Money>
{
    public static readonly Money Zero = new(0m);

    public static Money FromPence(int pence) => new(pence / 100m);

    public static Money operator +(Money a, Money b) => new(a.Amount + b.Amount);

    public static Money operator -(Money a, Money b) => new(a.Amount - b.Amount);

    public Money Times(int quantity) => new(Amount * quantity);

    public Money Percent(int percent) =>
        new(Math.Round(Amount * percent / 100m, 2, MidpointRounding.AwayFromZero));

    public int CompareTo(Money other) => Amount.CompareTo(other.Amount);

    public string Format() => "£" + Amount.ToString("0.00", CultureInfo.InvariantCulture);
}
EOF
write_discount 25m
write_pricing 'Money.FromPence(catalog.UnitPricePence(sku))'
cat > tests/Billing.Tests/MoneyTests.cs <<'EOF'
using System.Globalization;

namespace Billing.Tests;

public class MoneyTests
{
    [Fact]
    public void Adds_and_subtracts()
    {
        Assert.Equal(new Money(3.50m), new Money(2.00m) + new Money(1.50m));
        Assert.Equal(new Money(0.50m), new Money(2.00m) - new Money(1.50m));
    }

    [Fact]
    public void Multiplies_by_a_quantity()
    {
        Assert.Equal(new Money(59.97m), new Money(19.99m).Times(3));
    }

    [Theory]
    [InlineData("19.99", 10, "2.00")]
    [InlineData("19.95", 10, "2.00")]
    [InlineData("19.94", 10, "1.99")]
    public void Takes_a_percentage_rounding_half_away_from_zero(string amount, int percent, string expected)
    {
        Assert.Equal(new Money(decimal.Parse(expected, CultureInfo.InvariantCulture)), new Money(decimal.Parse(amount, CultureInfo.InvariantCulture)).Percent(percent));
    }

    [Theory]
    [InlineData("19.99", "£19.99")]
    [InlineData("0.05", "£0.05")]
    [InlineData("1200", "£1200.00")]
    public void Formats_as_pounds_and_pence(string amount, string expected)
    {
        Assert.Equal(expected, new Money(decimal.Parse(amount, CultureInfo.InvariantCulture)).Format());
    }

    [Fact]
    public void Formats_the_same_whatever_the_culture()
    {
        var before = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = new CultureInfo("de-DE");
            Assert.Equal("£1234.50", new Money(1234.50m).Format());
        }
        finally
        {
            CultureInfo.CurrentCulture = before;
        }
    }

    [Fact]
    public void Converts_catalog_pence()
    {
        Assert.Equal(new Money(8.99m), Money.FromPence(899));
        Assert.Equal(Money.Zero, Money.FromPence(0));
    }

    [Fact]
    public void Orders_by_amount()
    {
        Assert.True(new Money(1.00m).CompareTo(new Money(0.99m)) > 0);
    }
}
EOF
cat > tests/Billing.Tests/InvoiceTests.cs <<'EOF'
namespace Billing.Tests;

public class InvoiceTests
{
    [Fact]
    public void Sums_its_lines()
    {
        var invoice = new Invoice()
            .AddLine("MUG", new Money(8.99m), 2)
            .AddLine("TEA", new Money(4.50m), 1);

        Assert.Equal(new Money(22.48m), invoice.Subtotal);
    }

    [Fact]
    public void Refuses_a_line_with_no_units()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => new Invoice().AddLine("MUG", new Money(8.99m), 0));
    }

    [Fact]
    public void Takes_the_discount_off_the_subtotal()
    {
        var invoice = new Invoice().AddLine("MUG", new Money(10.00m), 2);

        Assert.Equal(new Money(18.00m), invoice.Total(Discount.Loyalty));
    }

    [Fact]
    public void Caps_the_discount()
    {
        var invoice = new Invoice().AddLine("KETTLE", new Money(400.00m), 1);

        Assert.Equal(new Money(375.00m), invoice.Total(Discount.Loyalty));
    }
}
EOF
write_pricing_tests 22.48m
write_receipt_tests 8.99m 10.00m
cat > docs/money.md <<'EOF'
# Money

`Money` is the one type that carries an amount. It holds a decimal amount in
pounds, rounded to the penny only where a percentage is taken, and `Format()`
renders it with two decimals whatever the machine's culture.

## Moving from pence

Until this change `Money` counted integer pence. Nothing in the library still
passes pence: `git grep -n "new Money("` finds each place an amount is built,
and every one of them in `src/` and `tests/` now passes pounds.

The catalog service still answers in integer pence, so `CatalogPricing`
converts at the boundary with `Money.FromPence`. Nothing else should need it.
EOF
git add -A
commit 1773054000 "Money holds a decimal amount in pounds instead of integer pence"

cat > src/Billing/MoneyParser.cs <<'EOF'
using System.Globalization;

namespace Billing;

public static class MoneyParser
{
    public static bool TryParse(string? text, out Money money)
    {
        money = Money.Zero;
        if (string.IsNullOrWhiteSpace(text))
        {
            return false;
        }

        var trimmed = text.Trim();
        if (trimmed.StartsWith('£'))
        {
            trimmed = trimmed[1..];
        }

        if (!decimal.TryParse(trimmed, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out var amount))
        {
            return false;
        }

        if (decimal.Round(amount, 2) != amount)
        {
            return false;
        }

        money = new Money(amount);
        return true;
    }

    public static Money Parse(string text) =>
        TryParse(text, out var money)
            ? money
            : throw new FormatException($"'{text}' is not an amount in pounds with at most two decimals.");
}
EOF
cat > tests/Billing.Tests/MoneyParserTests.cs <<'EOF'
using System.Globalization;

namespace Billing.Tests;

public class MoneyParserTests
{
    [Theory]
    [InlineData("12.34", "12.34")]
    [InlineData("£12.34", "12.34")]
    [InlineData("  £7  ", "7")]
    [InlineData("1250.50", "1250.50")]
    [InlineData("0.05", "0.05")]
    [InlineData("£0", "0")]
    [InlineData("100.5", "100.50")]
    public void Reads_an_amount_in_pounds(string text, string expected)
    {
        Assert.True(MoneyParser.TryParse(text, out var money));
        Assert.Equal(new Money(decimal.Parse(expected, CultureInfo.InvariantCulture)), money);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("twelve")]
    [InlineData("12.345")]
    [InlineData("££12")]
    [InlineData("12.3.4")]
    [InlineData("12p")]
    [InlineData("£")]
    [InlineData("-3.10")]
    [InlineData("1,250.50")]
    public void Refuses_what_is_not_an_amount(string? text)
    {
        Assert.False(MoneyParser.TryParse(text, out var money));
        Assert.Equal(Money.Zero, money);
    }

    [Fact]
    public void Parse_returns_the_amount()
    {
        Assert.Equal(new Money(19.99m), MoneyParser.Parse("£19.99"));
    }

    [Fact]
    public void Parse_names_the_text_it_refused()
    {
        var error = Assert.Throws<FormatException>(() => MoneyParser.Parse("12.345"));
        Assert.Contains("12.345", error.Message);
    }

    [Fact]
    public void Round_trips_what_format_writes()
    {
        var amount = new Money(1200.00m);

        Assert.Equal(amount, MoneyParser.Parse(amount.Format()));
    }
}
EOF
cat >> docs/money.md <<'EOF'

## Typed amounts

`MoneyParser` reads an amount a person typed: an optional `£`, then digits
with at most two decimals. Anything else is refused rather than guessed at, so
`12.345` is an error, not `£12.35`, and so are a sign and a thousands separator.
EOF
git add -A
commit 1773070200 "Parse amounts a person typed in pounds"

cat > src/Billing/Instalments.cs <<'EOF'
namespace Billing;

public static class Instalments
{
    public static IReadOnlyList<Money> Split(Money total, int count)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(count);
        if (total.Amount < 0m)
        {
            throw new ArgumentOutOfRangeException(nameof(total), total.Amount, "Only a total of zero or more can be split.");
        }

        var pence = total.Amount * 100m;
        if (decimal.Truncate(pence) != pence)
        {
            throw new ArgumentException("A total holding a fraction of a penny cannot be split.", nameof(total));
        }

        var share = decimal.Floor(pence / count);
        var remainder = pence - share * count;
        var parts = new List<Money>(count);
        for (var i = 0; i < count; i++)
        {
            parts.Add(new Money((share + (i < remainder ? 1m : 0m)) / 100m));
        }

        return parts;
    }
}
EOF
cat > src/Billing/Receipt.cs <<'EOF'
namespace Billing;

public static class Receipt
{
    public static IReadOnlyList<string> Render(Invoice invoice, Discount? discount = null)
    {
        var rows = invoice.Lines
            .Select(line => $"{line.Sku} x{line.Quantity}  {line.Total.Format()}")
            .ToList();
        if (discount is not null)
        {
            rows.Add($"Discount  -{discount.AmountOff(invoice.Subtotal).Format()}");
        }

        rows.Add($"Total  {invoice.Total(discount).Format()}");
        return rows;
    }

    public static IReadOnlyList<string> RenderWithInstalments(Invoice invoice, int count, Discount? discount = null)
    {
        var rows = Render(invoice, discount).ToList();
        var parts = Instalments.Split(invoice.Total(discount), count);
        for (var i = 0; i < parts.Count; i++)
        {
            rows.Add($"Instalment {i + 1} of {parts.Count}  {parts[i].Format()}");
        }

        return rows;
    }
}
EOF
cat > tests/Billing.Tests/InstalmentsTests.cs <<'EOF'
using System.Globalization;

namespace Billing.Tests;

public class InstalmentsTests
{
    [Fact]
    public void Gives_the_leftover_pence_to_the_first_instalments()
    {
        Assert.Equal(
            [new Money(3.34m), new Money(3.33m), new Money(3.33m)],
            Instalments.Split(new Money(10.00m), 3));
    }

    [Theory]
    [InlineData("10.00", 3)]
    [InlineData("0.05", 4)]
    [InlineData("1250.99", 12)]
    [InlineData("0", 2)]
    public void Instalments_add_up_to_the_total(string amount, int count)
    {
        var total = new Money(decimal.Parse(amount, CultureInfo.InvariantCulture));

        var parts = Instalments.Split(total, count);

        Assert.Equal(count, parts.Count);
        Assert.Equal(total, parts.Aggregate(Money.Zero, (sum, part) => sum + part));
    }

    [Fact]
    public void A_single_instalment_is_the_whole_total()
    {
        Assert.Equal([new Money(19.99m)], Instalments.Split(new Money(19.99m), 1));
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-2)]
    public void Refuses_a_count_below_one(int count)
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => Instalments.Split(new Money(10.00m), count));
    }

    [Fact]
    public void Refuses_a_negative_total()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => Instalments.Split(new Money(-1.00m), 2));
    }

    [Fact]
    public void Refuses_a_fraction_of_a_penny()
    {
        Assert.Throws<ArgumentException>(() => Instalments.Split(new Money(10.005m), 2));
    }
}
EOF
cat >> tests/Billing.Tests/ReceiptTests.cs <<'EOF'

public class ReceiptInstalmentTests
{
    [Fact]
    public void Lists_each_instalment_after_the_total()
    {
        var invoice = new Invoice().AddLine("KETTLE", new Money(10.00m), 1);

        Assert.Equal(
            [
                "KETTLE x1  £10.00",
                "Total  £10.00",
                "Instalment 1 of 3  £3.34",
                "Instalment 2 of 3  £3.33",
                "Instalment 3 of 3  £3.33",
            ],
            Receipt.RenderWithInstalments(invoice, 3));
    }

    [Fact]
    public void Splits_the_discounted_total()
    {
        var invoice = new Invoice().AddLine("MUG", new Money(10.00m), 2);

        var rows = Receipt.RenderWithInstalments(invoice, 2, Discount.Loyalty);

        Assert.Equal("Instalment 1 of 2  £9.00", rows[^2]);
        Assert.Equal("Instalment 2 of 2  £9.00", rows[^1]);
    }

    [Fact]
    public void Refuses_to_split_into_no_instalments()
    {
        var invoice = new Invoice().AddLine("MUG", new Money(10.00m), 1);

        Assert.Throws<ArgumentOutOfRangeException>(() => Receipt.RenderWithInstalments(invoice, 0));
    }
}
EOF
cat >> docs/money.md <<'EOF'

## Instalments

`Instalments.Split` divides a total into equal instalments to the penny. The
pence a division leaves over go one each to the first instalments, so £10.00
in three is £3.34, £3.33 and £3.33, and the instalments always add up to the
total. A total holding a fraction of a penny is refused rather than rounded.
A receipt lists the instalments after its total.
EOF
cat > CHANGELOG.md <<'EOF'
# Changelog

## Unreleased

- `Money` holds a decimal amount in pounds instead of integer pence; the
  catalog's pence are converted once, in `CatalogPricing`.
- `MoneyParser` reads an amount a person typed in pounds.
- `Instalments.Split` divides a total into instalments to the penny, and a
  receipt can list them.
EOF
git add -A
commit 1773134100 "Split a total into instalments to the penny"

git checkout -q main
"$dotnet" restore Billing.sln >/dev/null
